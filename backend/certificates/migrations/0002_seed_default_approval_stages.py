from django.db import migrations


def seed_stages(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    ApprovalStage = apps.get_model('certificates', 'ApprovalStage')

    mentors_group, _ = Group.objects.get_or_create(name='Mentors')
    rm_group, _ = Group.objects.get_or_create(name='RM')

    ApprovalStage.objects.get_or_create(
        order=1, defaults={'name': 'Mentor Tech Approval', 'approver_group': mentors_group, 'is_active': True},
    )
    ApprovalStage.objects.get_or_create(
        order=2, defaults={'name': 'RM Systems Approval', 'approver_group': rm_group, 'is_active': True},
    )


def unseed_stages(apps, schema_editor):
    ApprovalStage = apps.get_model('certificates', 'ApprovalStage')
    ApprovalStage.objects.filter(order__in=[1, 2]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('certificates', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(seed_stages, unseed_stages),
    ]
