import uuid

from django.http import HttpResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from enrollments.models import Enrollment

from .models import ApprovalStage, Certificate, CertificateRequest
from .pdf import render_certificate_pdf
from .serializers import CertificateRequestSubmitSerializer
from .services import get_cohort_completion, send_admin_priority_email


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def certificate_status(request):
    """Per-enrollment eligibility/request/certificate status for the current user."""
    user = request.user
    enrollments = Enrollment.objects.filter(user=user).select_related('cohort')

    data = []
    for enrollment in enrollments:
        cohort = enrollment.cohort
        completion = get_cohort_completion(user, cohort)
        latest_request = (
            CertificateRequest.objects.filter(user=user, cohort=cohort)
            .order_by('-submitted_at')
            .select_related('certificate')
            .first()
        )

        entry = {
            'cohortSlug': cohort.slug,
            'cohortName': cohort.name,
            'eligible': completion['eligible'],
            'overallPercent': completion['overall_percent'],
            'request': None,
            'certificate': None,
        }
        if latest_request:
            decisions_by_stage = {
                d.stage_id: d.decision for d in latest_request.stage_decisions.all()
            }
            stages = [
                {
                    'name': stage.name,
                    'order': stage.order,
                    'decision': decisions_by_stage.get(stage.id),
                }
                for stage in ApprovalStage.objects.filter(is_active=True).order_by('order')
            ]
            entry['request'] = {
                'id': latest_request.id,
                'status': latest_request.status,
                'submittedAt': latest_request.submitted_at.isoformat(),
                'rejectionReason': latest_request.rejection_reason,
                'stages': stages,
            }
            cert = getattr(latest_request, 'certificate', None)
            if cert:
                entry['certificate'] = {
                    'verificationId': str(cert.verification_id),
                    'certificateNumber': cert.certificate_number,
                    'issuedAt': cert.issued_at.isoformat(),
                    'revoked': cert.revoked,
                }
        data.append(entry)

    return Response({'certificates': data})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_certificate_request(request):
    user = request.user
    cohort_slug = request.data.get('cohortSlug')
    if not cohort_slug:
        return Response({'error': 'cohortSlug is required'}, status=400)

    enrollment = Enrollment.objects.filter(
        user=user, cohort__slug=cohort_slug
    ).select_related('cohort').first()
    if not enrollment:
        return Response({'error': 'Not enrolled in this course'}, status=403)

    cohort = enrollment.cohort
    completion = get_cohort_completion(user, cohort)
    if not completion['eligible']:
        return Response(
            {'error': 'You have not yet completed all modules of this course.'}, status=400
        )

    already_open = CertificateRequest.objects.filter(
        user=user, cohort=cohort,
        status__in=[CertificateRequest.STATUS_PENDING, CertificateRequest.STATUS_APPROVED],
    ).exists()
    if already_open:
        return Response(
            {'error': 'You already have a pending or approved request for this course.'}, status=400
        )

    serializer = CertificateRequestSubmitSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({'errors': serializer.errors}, status=400)

    cert_request = serializer.save(user=user, cohort=cohort)
    send_admin_priority_email(cert_request)

    return Response(
        {'message': 'Request submitted. You will be notified once reviewed.', 'id': cert_request.id},
        status=201,
    )


@api_view(['GET'])
@permission_classes([AllowAny])
def verify_certificate(request, verification_id):
    """Public, no-login verification lookup — GET /api/certificates/verify/<uuid>."""
    try:
        vid = uuid.UUID(str(verification_id))
    except ValueError:
        return Response({'error': 'Invalid certificate ID.'}, status=404)

    certificate = Certificate.objects.select_related('user', 'cohort').filter(verification_id=vid).first()
    if not certificate:
        return Response({'error': 'Certificate not found.'}, status=404)

    return Response({
        'valid': not certificate.revoked,
        'certificateNumber': certificate.certificate_number,
        'studentName': certificate.user.get_full_name() or certificate.user.email,
        'cohortName': certificate.cohort.name,
        'issuedAt': certificate.issued_at.isoformat(),
        'revoked': certificate.revoked,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def download_certificate(request, verification_id):
    """Public PDF download — GET /api/certificates/<uuid>/download."""
    try:
        vid = uuid.UUID(str(verification_id))
    except ValueError:
        return Response({'error': 'Invalid certificate ID.'}, status=404)

    certificate = Certificate.objects.select_related('user', 'cohort').filter(
        verification_id=vid, revoked=False
    ).first()
    if not certificate:
        return Response({'error': 'Certificate not found.'}, status=404)

    pdf_bytes = render_certificate_pdf(certificate)
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{certificate.certificate_number}.pdf"'
    return response
