# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# Generated manually to match Django 6.0.11 conventions for payments models.

import uuid
from decimal import Decimal

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('cohorts', '0009_add_hero_video_url'),
        ('enrollments', '0002_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Order',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    'user_email',
                    models.EmailField(
                        blank=True,
                        db_index=True,
                        help_text='Email snapshot captured at order creation for reconciliation and support.',
                        max_length=254,
                    ),
                ),
                (
                    'razorpay_order_id',
                    models.CharField(
                        blank=True,
                        help_text='Razorpay order ID (order_xxx). Unique when present.',
                        max_length=100,
                        null=True,
                        unique=True,
                    ),
                ),
                ('receipt', models.CharField(blank=True, db_index=True, max_length=100)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=12)),
                ('currency', models.CharField(default='INR', max_length=3)),
                (
                    'status',
                    models.CharField(
                        choices=[
                            ('created', 'Created'),
                            ('attempted', 'Attempted'),
                            ('paid', 'Paid'),
                            ('failed', 'Failed'),
                            ('cancelled', 'Cancelled'),
                            ('partially_refunded', 'Partially Refunded'),
                            ('refunded', 'Refunded'),
                        ],
                        db_index=True,
                        default='created',
                        max_length=24,
                    ),
                ),
                (
                    'source',
                    models.CharField(
                        choices=[
                            ('checkout', 'Checkout'),
                            ('backfill', 'Enrollment Backfill'),
                            ('manual', 'Manual'),
                        ],
                        db_index=True,
                        default='checkout',
                        max_length=24,
                    ),
                ),
                ('notes', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                (
                    'cohort',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='payment_orders',
                        to='cohorts.cohort',
                    ),
                ),
                (
                    'enrollment',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='payment_orders',
                        to='enrollments.enrollment',
                    ),
                ),
                (
                    'pricing_plan',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='payment_orders',
                        to='cohorts.pricingplan',
                    ),
                ),
                (
                    'user',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='payment_orders',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                'db_table': 'payment_orders',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='Payment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    'payer_email',
                    models.EmailField(
                        blank=True,
                        db_index=True,
                        help_text='Email snapshot of the payer for fast admin search and support.',
                        max_length=254,
                    ),
                ),
                (
                    'razorpay_payment_id',
                    models.CharField(
                        blank=True,
                        help_text='Razorpay payment ID (pay_xxx). Guarantees one row per gateway charge.',
                        max_length=100,
                        null=True,
                        unique=True,
                    ),
                ),
                (
                    'razorpay_order_id',
                    models.CharField(
                        blank=True,
                        db_index=True,
                        help_text='Denormalized Razorpay order ID (order_xxx) for reconciliation lookups.',
                        max_length=100,
                    ),
                ),
                ('signature_verified', models.BooleanField(default=False)),
                ('method', models.CharField(blank=True, max_length=32)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=12)),
                ('currency', models.CharField(default='INR', max_length=3)),
                ('fee', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=12)),
                ('tax', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=12)),
                (
                    'status',
                    models.CharField(
                        choices=[
                            ('created', 'Created'),
                            ('authorized', 'Authorized'),
                            ('captured', 'Captured'),
                            ('failed', 'Failed'),
                            ('partially_refunded', 'Partially Refunded'),
                            ('refunded', 'Refunded'),
                        ],
                        db_index=True,
                        default='created',
                        max_length=24,
                    ),
                ),
                (
                    'source',
                    models.CharField(
                        choices=[
                            ('checkout', 'Checkout'),
                            ('backfill', 'Enrollment Backfill'),
                            ('manual', 'Manual'),
                        ],
                        db_index=True,
                        default='checkout',
                        max_length=24,
                    ),
                ),
                ('captured_at', models.DateTimeField(blank=True, db_index=True, null=True)),
                ('error_code', models.CharField(blank=True, max_length=64)),
                ('error_description', models.TextField(blank=True)),
                ('raw_payload', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                (
                    'cohort',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='payments',
                        to='cohorts.cohort',
                    ),
                ),
                (
                    'order',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='payments',
                        to='payments.order',
                    ),
                ),
                (
                    'user',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='payments',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                'db_table': 'payments',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='Refund',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    'razorpay_refund_id',
                    models.CharField(
                        blank=True,
                        help_text='Razorpay refund ID (rfnd_xxx). Unique when present.',
                        max_length=100,
                        null=True,
                        unique=True,
                    ),
                ),
                ('amount', models.DecimalField(decimal_places=2, max_digits=12)),
                ('currency', models.CharField(default='INR', max_length=3)),
                (
                    'status',
                    models.CharField(
                        choices=[
                            ('pending', 'Pending'),
                            ('processed', 'Processed'),
                            ('failed', 'Failed'),
                        ],
                        db_index=True,
                        default='pending',
                        max_length=20,
                    ),
                ),
                ('reason', models.TextField(blank=True)),
                ('processed_at', models.DateTimeField(blank=True, null=True)),
                ('raw_payload', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                (
                    'initiated_by',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='initiated_refunds',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    'payment',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='refunds',
                        to='payments.payment',
                    ),
                ),
            ],
            options={
                'db_table': 'payment_refunds',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='WebhookEvent',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('provider', models.CharField(default='razorpay', max_length=32)),
                (
                    'event_id',
                    models.CharField(
                        help_text='Provider webhook event ID (e.g. x-razorpay-event-id) for idempotency.',
                        max_length=100,
                        unique=True,
                    ),
                ),
                ('event_type', models.CharField(db_index=True, max_length=100)),
                (
                    'status',
                    models.CharField(
                        choices=[
                            ('pending', 'Pending'),
                            ('processed', 'Processed'),
                            ('ignored', 'Ignored'),
                            ('failed', 'Failed'),
                        ],
                        db_index=True,
                        default='pending',
                        max_length=20,
                    ),
                ),
                ('signature_verified', models.BooleanField(default=False)),
                ('payload', models.JSONField(default=dict)),
                ('error_message', models.TextField(blank=True)),
                ('received_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('processed_at', models.DateTimeField(blank=True, null=True)),
                (
                    'order',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='webhook_events',
                        to='payments.order',
                    ),
                ),
                (
                    'payment',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='webhook_events',
                        to='payments.payment',
                    ),
                ),
                (
                    'refund',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='webhook_events',
                        to='payments.refund',
                    ),
                ),
            ],
            options={
                'db_table': 'payment_webhook_events',
                'ordering': ['-received_at'],
            },
        ),
        migrations.CreateModel(
            name='LedgerEntry',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                (
                    'entry_type',
                    models.CharField(
                        choices=[
                            ('payment_captured', 'Payment Captured'),
                            ('refund_processed', 'Refund Processed'),
                            ('adjustment', 'Manual Adjustment'),
                        ],
                        db_index=True,
                        max_length=32,
                    ),
                ),
                (
                    'direction',
                    models.CharField(
                        choices=[
                            ('credit', 'Credit'),
                            ('debit', 'Debit'),
                        ],
                        db_index=True,
                        max_length=10,
                    ),
                ),
                ('amount', models.DecimalField(decimal_places=2, max_digits=12)),
                ('currency', models.CharField(default='INR', max_length=3)),
                ('description', models.CharField(max_length=255)),
                ('idempotency_key', models.CharField(max_length=128, unique=True)),
                ('metadata', models.JSONField(blank=True, default=dict)),
                ('occurred_at', models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                (
                    'cohort',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='ledger_entries',
                        to='cohorts.cohort',
                    ),
                ),
                (
                    'created_by',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='created_ledger_entries',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    'order',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='ledger_entries',
                        to='payments.order',
                    ),
                ),
                (
                    'payment',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='ledger_entries',
                        to='payments.payment',
                    ),
                ),
                (
                    'refund',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='ledger_entries',
                        to='payments.refund',
                    ),
                ),
                (
                    'user',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name='ledger_entries',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                'verbose_name': 'Ledger Entry',
                'verbose_name_plural': 'Ledger Entries',
                'db_table': 'payment_ledger_entries',
                'ordering': ['-occurred_at', '-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='order',
            index=models.Index(fields=['status', 'created_at'], name='pay_order_status_created_idx'),
        ),
        migrations.AddIndex(
            model_name='order',
            index=models.Index(fields=['cohort', 'status'], name='pay_order_cohort_status_idx'),
        ),
        migrations.AddIndex(
            model_name='order',
            index=models.Index(fields=['user', 'created_at'], name='pay_order_user_created_idx'),
        ),
        migrations.AddConstraint(
            model_name='order',
            constraint=models.CheckConstraint(
                condition=models.Q(('amount__gte', 0)),
                name='payment_order_amount_non_negative',
            ),
        ),
        migrations.AddIndex(
            model_name='payment',
            index=models.Index(fields=['status', 'created_at'], name='payment_status_created_idx'),
        ),
        migrations.AddIndex(
            model_name='payment',
            index=models.Index(fields=['cohort', 'status'], name='payment_cohort_status_idx'),
        ),
        migrations.AddIndex(
            model_name='payment',
            index=models.Index(fields=['payer_email', 'status'], name='payment_email_status_idx'),
        ),
        migrations.AddConstraint(
            model_name='payment',
            constraint=models.CheckConstraint(
                condition=models.Q(('amount__gte', 0)),
                name='payment_amount_non_negative',
            ),
        ),
        migrations.AddConstraint(
            model_name='payment',
            constraint=models.CheckConstraint(
                condition=models.Q(('fee__gte', 0)),
                name='payment_fee_non_negative',
            ),
        ),
        migrations.AddConstraint(
            model_name='payment',
            constraint=models.CheckConstraint(
                condition=models.Q(('tax__gte', 0)),
                name='payment_tax_non_negative',
            ),
        ),
        migrations.AddConstraint(
            model_name='payment',
            constraint=models.UniqueConstraint(
                condition=models.Q(('source', 'backfill')),
                fields=('order',),
                name='uniq_backfill_payment_per_order',
            ),
        ),
        migrations.AddIndex(
            model_name='refund',
            index=models.Index(fields=['status', 'created_at'], name='pay_refund_status_created_idx'),
        ),
        migrations.AddIndex(
            model_name='refund',
            index=models.Index(fields=['payment', 'status'], name='pay_refund_payment_status_idx'),
        ),
        migrations.AddConstraint(
            model_name='refund',
            constraint=models.CheckConstraint(
                condition=models.Q(('amount__gt', 0)),
                name='refund_amount_positive',
            ),
        ),
        migrations.AddIndex(
            model_name='webhookevent',
            index=models.Index(fields=['event_type', 'status'], name='pay_wh_type_status_idx'),
        ),
        migrations.AddIndex(
            model_name='webhookevent',
            index=models.Index(fields=['status', 'received_at'], name='pay_wh_status_received_idx'),
        ),
        migrations.AddIndex(
            model_name='ledgerentry',
            index=models.Index(fields=['entry_type', 'occurred_at'], name='pay_ledger_type_occ_idx'),
        ),
        migrations.AddIndex(
            model_name='ledgerentry',
            index=models.Index(fields=['cohort', 'occurred_at'], name='pay_ledger_cohort_occ_idx'),
        ),
        migrations.AddIndex(
            model_name='ledgerentry',
            index=models.Index(fields=['direction', 'currency'], name='pay_ledger_dir_curr_idx'),
        ),
        migrations.AddConstraint(
            model_name='ledgerentry',
            constraint=models.CheckConstraint(
                condition=models.Q(('amount__gt', 0)),
                name='ledger_entry_amount_positive',
            ),
        ),
        migrations.AddConstraint(
            model_name='ledgerentry',
            constraint=models.UniqueConstraint(
                condition=models.Q(('entry_type', 'payment_captured'), ('payment__isnull', False)),
                fields=('payment', 'entry_type'),
                name='uniq_ledger_payment_captured',
            ),
        ),
        migrations.AddConstraint(
            model_name='ledgerentry',
            constraint=models.UniqueConstraint(
                condition=models.Q(('entry_type', 'refund_processed'), ('refund__isnull', False)),
                fields=('refund', 'entry_type'),
                name='uniq_ledger_refund_processed',
            ),
        ),
    ]
