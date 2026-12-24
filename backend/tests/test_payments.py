# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Tests for payments models, constraints, ledger service, backfill migration, and admin."""
import csv
import importlib
import io
from datetime import timedelta
from decimal import Decimal

from django.apps import apps as django_apps
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from cohorts.models import Cohort
from enrollments.models import Enrollment
from payments.admin import _safe_csv_cell
from payments.ledger import (
    net_revenue,
    record_adjustment,
    record_payment_captured,
    record_refund_processed,
)
from payments.models import LedgerEntry, Order, Payment, Refund, WebhookEvent

User = get_user_model()
backfill_migration = importlib.import_module('payments.migrations.0002_backfill_from_enrollments')


def make_user(email='payer@example.com', **kwargs):
    return User.objects.create_user(
        username=email,
        email=email,
        password='TestPassword123!',
        **kwargs,
    )


def make_cohort(slug='payments-test-cohort', name='Systems Cohort', price=Decimal('4999.00')):
    return Cohort.objects.create(
        name=name,
        slug=slug,
        description='Test cohort for payments',
        color='from-blue-500 to-indigo-500',
        image='https://example.com/cohort.png',
        duration='8 weeks',
        level='Intermediate',
        start_date='2026-05-01',
        price=price,
        original_price=price,
        is_active=True,
    )


class PaymentModelsAndConstraintsTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.cohort = make_cohort()
        self.order = Order.objects.create(
            user=self.user,
            cohort=self.cohort,
            razorpay_order_id='order_test_001',
            amount=Decimal('4999.00'),
            currency='inr',
            status=Order.Status.PAID,
        )

    def test_order_defaults_and_snapshots(self):
        self.assertEqual(self.order.currency, 'INR')
        self.assertEqual(self.order.user_email, self.user.email)
        self.assertEqual(self.order.amount_paise, 499900)
        self.assertIn('order_test_001', str(self.order))

    def test_blank_external_ids_normalize_to_none_allowing_multiple_rows(self):
        o1 = Order.objects.create(
            user=self.user,
            cohort=self.cohort,
            razorpay_order_id='',
            amount=Decimal('100.00'),
        )
        o2 = Order.objects.create(
            user=self.user,
            cohort=self.cohort,
            razorpay_order_id='   ',
            amount=Decimal('200.00'),
        )
        self.assertIsNone(o1.razorpay_order_id)
        self.assertIsNone(o2.razorpay_order_id)

        p1 = Payment.objects.create(order=o1, razorpay_payment_id='', amount=Decimal('100.00'))
        p2 = Payment.objects.create(order=o2, razorpay_payment_id='  ', amount=Decimal('200.00'))
        self.assertIsNone(p1.razorpay_payment_id)
        self.assertIsNone(p2.razorpay_payment_id)

    def test_razorpay_ids_must_be_unique(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Order.objects.create(
                    user=self.user,
                    cohort=self.cohort,
                    razorpay_order_id='order_test_001',
                    amount=Decimal('100.00'),
                )

        payment = Payment.objects.create(
            order=self.order,
            razorpay_payment_id='pay_unique_001',
            amount=Decimal('4999.00'),
            status=Payment.Status.CAPTURED,
        )
        self.assertEqual(payment.payer_email, self.user.email)
        self.assertEqual(payment.razorpay_order_id, 'order_test_001')
        self.assertEqual(payment.cohort_id, self.cohort.id)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Payment.objects.create(
                    order=self.order,
                    razorpay_payment_id='pay_unique_001',
                    amount=Decimal('4999.00'),
                    status=Payment.Status.CAPTURED,
                )

        Refund.objects.create(
            payment=payment,
            razorpay_refund_id='rfnd_unique_001',
            amount=Decimal('1000.00'),
            status=Refund.Status.PENDING,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Refund.objects.create(
                    payment=payment,
                    razorpay_refund_id='rfnd_unique_001',
                    amount=Decimal('500.00'),
                    status=Refund.Status.PENDING,
                )

        WebhookEvent.objects.create(
            event_id='evt_unique_001',
            event_type='payment.captured',
            payload={'event': 'payment.captured'},
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                WebhookEvent.objects.create(
                    event_id='evt_unique_001',
                    event_type='payment.captured',
                    payload={'event': 'payment.captured'},
                )

    def test_amount_check_constraints(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Order.objects.create(
                    user=self.user,
                    cohort=self.cohort,
                    amount=Decimal('-1.00'),
                )

        payment = Payment.objects.create(
            order=self.order,
            razorpay_payment_id='pay_chk_001',
            amount=Decimal('500.00'),
            status=Payment.Status.CAPTURED,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Refund.objects.create(payment=payment, amount=Decimal('0.00'))

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Payment.objects.create(
                    order=self.order,
                    razorpay_payment_id='pay_chk_neg',
                    amount=Decimal('500.00'),
                    fee=Decimal('-1.00'),
                )

    def test_protect_prevents_cascading_deletes(self):
        payment = Payment.objects.create(
            order=self.order,
            razorpay_payment_id='pay_protect_001',
            amount=Decimal('4999.00'),
            status=Payment.Status.CAPTURED,
        )
        Refund.objects.create(
            payment=payment,
            razorpay_refund_id='rfnd_protect_001',
            amount=Decimal('100.00'),
            status=Refund.Status.PENDING,
        )
        with self.assertRaises(ProtectedError):
            self.order.delete()
        with self.assertRaises(ProtectedError):
            payment.delete()

    def test_refund_validation_and_totals(self):
        payment = Payment.objects.create(
            order=self.order,
            razorpay_payment_id='pay_refund_cap',
            amount=Decimal('1000.00'),
            currency='INR',
            status=Payment.Status.CAPTURED,
        )
        Refund.objects.create(
            payment=payment,
            razorpay_refund_id='rfnd_done',
            amount=Decimal('600.00'),
            status=Refund.Status.PROCESSED,
        )
        # Failed refunds should not count against refundable balance.
        Refund.objects.create(
            payment=payment,
            razorpay_refund_id='rfnd_failed',
            amount=Decimal('500.00'),
            status=Refund.Status.FAILED,
        )
        self.assertEqual(payment.total_refunded, Decimal('600.00'))
        self.assertEqual(payment.refundable_amount, Decimal('400.00'))

        over_refund = Refund(
            payment=payment,
            amount=Decimal('400.01'),
            currency='INR',
            status=Refund.Status.PENDING,
        )
        with self.assertRaises(ValidationError):
            over_refund.full_clean()

        wrong_currency = Refund(
            payment=payment,
            amount=Decimal('100.00'),
            currency='USD',
            status=Refund.Status.PENDING,
        )
        with self.assertRaises(ValidationError):
            wrong_currency.full_clean()


class LedgerTests(TestCase):
    def setUp(self):
        self.user = make_user('ledger@example.com')
        self.cohort_a = make_cohort(slug='ledger-a', name='Cohort A')
        self.cohort_b = make_cohort(slug='ledger-b', name='Cohort B')
        self.order_a = Order.objects.create(
            user=self.user,
            cohort=self.cohort_a,
            razorpay_order_id='order_ledger_a',
            amount=Decimal('2000.00'),
            status=Order.Status.PAID,
        )
        self.payment_a = Payment.objects.create(
            order=self.order_a,
            razorpay_payment_id='pay_ledger_a',
            amount=Decimal('2000.00'),
            status=Payment.Status.CAPTURED,
            captured_at=timezone.now(),
        )

    def test_ledger_entry_is_immutable(self):
        entry, created = record_payment_captured(self.payment_a)
        self.assertTrue(created)
        self.assertEqual(entry.signed_amount, Decimal('2000.00'))

        entry.description = 'tampered'
        with self.assertRaises(ValidationError):
            entry.save()

        with self.assertRaises(ValidationError):
            entry.delete()

    def test_record_payment_and_refund_are_idempotent(self):
        entry1, created1 = record_payment_captured(self.payment_a)
        entry2, created2 = record_payment_captured(self.payment_a)
        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(entry1.pk, entry2.pk)

        refund = Refund.objects.create(
            payment=self.payment_a,
            razorpay_refund_id='rfnd_ledger_a',
            amount=Decimal('500.00'),
            status=Refund.Status.PROCESSED,
            processed_at=timezone.now(),
        )
        r_entry1, r_created1 = record_refund_processed(refund)
        r_entry2, r_created2 = record_refund_processed(refund)
        self.assertTrue(r_created1)
        self.assertFalse(r_created2)
        self.assertEqual(r_entry1.pk, r_entry2.pk)
        self.assertEqual(r_entry1.signed_amount, Decimal('-500.00'))

        self.assertEqual(net_revenue(cohort=self.cohort_a), Decimal('1500.00'))

    def test_ledger_status_guards_and_adjustments(self):
        failed_payment = Payment.objects.create(
            order=self.order_a,
            razorpay_payment_id='pay_failed_guard',
            amount=Decimal('2000.00'),
            status=Payment.Status.FAILED,
        )
        with self.assertRaises(ValidationError):
            record_payment_captured(failed_payment)

        pending_refund = Refund.objects.create(
            payment=self.payment_a,
            amount=Decimal('200.00'),
            status=Refund.Status.PENDING,
        )
        with self.assertRaises(ValidationError):
            record_refund_processed(pending_refund)

        order_b = Order.objects.create(
            user=self.user,
            cohort=self.cohort_b,
            razorpay_order_id='order_ledger_b',
            amount=Decimal('500.00'),
            status=Order.Status.PAID,
        )
        record_adjustment(
            direction=LedgerEntry.Direction.CREDIT,
            amount=Decimal('500.00'),
            description='Manual bank transfer',
            idempotency_key='adj:manual:001',
            order=order_b,
            cohort=self.cohort_b,
            user=self.user,
        )
        self.assertEqual(net_revenue(cohort=self.cohort_b), Decimal('500.00'))
        self.assertEqual(net_revenue(cohort=self.cohort_a), Decimal('0.00'))

    def test_ledger_unique_constraints_block_duplicate_captured_entries(self):
        record_payment_captured(self.payment_a)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                LedgerEntry.objects.create(
                    entry_type=LedgerEntry.EntryType.PAYMENT_CAPTURED,
                    direction=LedgerEntry.Direction.CREDIT,
                    amount=Decimal('2000.00'),
                    payment=self.payment_a,
                    description='Duplicate attempt',
                    idempotency_key='different_key_same_payment',
                )

    def test_net_revenue_date_range_filter(self):
        now = timezone.now()
        old = now - timedelta(days=30)
        record_payment_captured(self.payment_a, occurred_at=old)
        self.assertEqual(net_revenue(start=now - timedelta(days=7)), Decimal('0.00'))
        self.assertEqual(net_revenue(end=now - timedelta(days=7)), Decimal('2000.00'))


class BackfillMigrationTests(TestCase):
    def setUp(self):
        self.user1 = make_user('bf1@example.com')
        self.user2 = make_user('bf2@example.com')
        self.user3 = make_user('bf3@example.com')
        self.cohort = make_cohort(slug='bf-cohort', name='Backfill Cohort')

        # Active paid enrollment (should backfill)
        self.paid = Enrollment.objects.create(
            user=self.user1,
            cohort=self.cohort,
            payment_id='pay_bf_001',
            order_id='order_bf_001',
            amount=Decimal('3000.00'),
            status='active',
        )
        # Duplicate payment_id on another enrollment (must NOT create a 2nd Payment row)
        self.dup = Enrollment.objects.create(
            user=self.user2,
            cohort=self.cohort,
            payment_id='pay_bf_001',
            order_id='order_bf_001',
            amount=Decimal('3000.00'),
            status='completed',
        )
        # Free enrollment (must be skipped)
        self.free = Enrollment.objects.create(
            user=self.user3,
            cohort=self.cohort,
            amount=Decimal('0.00'),
            status='active',
        )
        # Refunded enrollment (skipped until reconciled from Razorpay)
        self.user4 = make_user('bf4@example.com')
        self.refunded = Enrollment.objects.create(
            user=self.user4,
            cohort=self.cohort,
            payment_id='pay_bf_ref',
            order_id='order_bf_ref',
            amount=Decimal('3000.00'),
            status='refunded',
        )

    def test_backfill_is_idempotent_deduplicated_and_reversible(self):
        backfill_migration.backfill_from_enrollments(django_apps, None)
        self.assertEqual(Payment.objects.filter(source=Order.Source.BACKFILL).count(), 1)
        self.assertEqual(Payment.objects.filter(razorpay_payment_id='pay_bf_001').count(), 1)
        self.assertEqual(Order.objects.filter(source=Order.Source.BACKFILL).count(), 1)
        self.assertEqual(LedgerEntry.objects.count(), 1)
        self.assertEqual(net_revenue(cohort=self.cohort), Decimal('3000.00'))

        payment = Payment.objects.get(razorpay_payment_id='pay_bf_001')
        self.assertEqual(payment.captured_at, self.paid.enrolled_at)
        self.assertEqual(payment.payer_email, 'bf1@example.com')
        self.assertFalse(Payment.objects.filter(razorpay_payment_id='pay_bf_ref').exists())

        # Running a second time creates zero duplicates.
        backfill_migration.backfill_from_enrollments(django_apps, None)
        self.assertEqual(Payment.objects.filter(source=Order.Source.BACKFILL).count(), 1)
        self.assertEqual(Order.objects.filter(source=Order.Source.BACKFILL).count(), 1)
        self.assertEqual(LedgerEntry.objects.count(), 1)

        # Reverse removes only backfilled records.
        backfill_migration.reverse_backfill(django_apps, None)
        self.assertEqual(Payment.objects.filter(source=Order.Source.BACKFILL).count(), 0)
        self.assertEqual(Order.objects.filter(source=Order.Source.BACKFILL).count(), 0)
        self.assertEqual(LedgerEntry.objects.count(), 0)

    def test_backfill_handles_shared_order_id_with_distinct_payments(self):
        user_other = make_user('bf_shared@example.com')
        cohort2 = make_cohort(slug='bf-cohort-2', name='Backfill Cohort 2')
        Enrollment.objects.create(
            user=user_other,
            cohort=cohort2,
            payment_id='pay_bf_002',
            order_id='order_bf_001',
            amount=Decimal('2500.00'),
            status='active',
        )
        backfill_migration.backfill_from_enrollments(django_apps, None)
        self.assertEqual(Payment.objects.filter(source=Order.Source.BACKFILL).count(), 2)
        second = Payment.objects.get(razorpay_payment_id='pay_bf_002')
        self.assertIsNone(second.order.razorpay_order_id)
        self.assertEqual(second.order.notes.get('original_razorpay_order_id'), 'order_bf_001')


class PaymentsAdminTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_superuser(
            username='admin@example.com',
            email='admin@example.com',
            password='AdminPassword123!',
        )
        self.user = make_user('searchme@example.com')
        self.cohort = make_cohort(slug='admin-cohort', name='Admin Cohort')
        self.order = Order.objects.create(
            user=self.user,
            cohort=self.cohort,
            razorpay_order_id='order_admin_001',
            amount=Decimal('4999.00'),
            status=Order.Status.PAID,
        )
        self.payment = Payment.objects.create(
            order=self.order,
            razorpay_payment_id='pay_search_xyz',
            amount=Decimal('4999.00'),
            status=Payment.Status.CAPTURED,
            captured_at=timezone.now(),
        )
        self.client.force_login(self.staff)
        self.factory = RequestFactory()

    def test_all_models_registered_in_admin(self):
        for model in (Order, Payment, Refund, WebhookEvent, LedgerEntry):
            self.assertIn(model, admin.site._registry)

    def test_admin_search_by_razorpay_payment_id_and_email(self):
        url = reverse('admin:payments_payment_changelist')

        res_by_id = self.client.get(url, {'q': 'pay_search_xyz'})
        self.assertEqual(res_by_id.status_code, 200)
        self.assertContains(res_by_id, 'pay_search_xyz')

        res_by_email = self.client.get(url, {'q': 'searchme@example.com'})
        self.assertEqual(res_by_email.status_code, 200)
        self.assertContains(res_by_email, 'pay_search_xyz')

    def test_admin_filters_include_status_cohort_and_date(self):
        payment_admin = admin.site._registry[Payment]
        self.assertIn('status', payment_admin.list_filter)
        self.assertIn('cohort', payment_admin.list_filter)
        self.assertIn('created_at', payment_admin.list_filter)
        self.assertEqual(payment_admin.date_hierarchy, 'created_at')

    def test_admin_csv_export_and_formula_neutralization(self):
        self.assertEqual(_safe_csv_cell('=CMD|calc'), "'=CMD|calc")
        self.assertEqual(_safe_csv_cell('+123'), "'+123")
        self.assertEqual(_safe_csv_cell('normal'), 'normal')

        payment_admin = admin.site._registry[Payment]
        request = self.factory.get('/')
        request.user = self.staff
        response = payment_admin.export_payments_csv(request, Payment.objects.all())
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn('attachment; filename="payments.csv"', response['Content-Disposition'])

        rows = list(csv.reader(io.StringIO(response.content.decode('utf-8'))))
        self.assertEqual(rows[0][1], 'razorpay_payment_id')
        self.assertEqual(rows[1][1], 'pay_search_xyz')
        self.assertEqual(rows[1][3], 'searchme@example.com')

    def test_admin_audit_permissions(self):
        request = self.factory.get('/')
        request.user = self.staff

        ledger_admin = admin.site._registry[LedgerEntry]
        self.assertFalse(ledger_admin.has_add_permission(request))
        self.assertFalse(ledger_admin.has_change_permission(request))
        self.assertFalse(ledger_admin.has_delete_permission(request))

        wh_admin = admin.site._registry[WebhookEvent]
        self.assertFalse(wh_admin.has_add_permission(request))
        self.assertFalse(wh_admin.has_change_permission(request))
        self.assertFalse(wh_admin.has_delete_permission(request))

        payment_admin = admin.site._registry[Payment]
        self.assertFalse(payment_admin.has_delete_permission(request))
