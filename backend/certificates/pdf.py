import base64
from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string

LOGO_PATH = Path(__file__).resolve().parent / 'static' / 'certificates' / 'AlgoU_yc_black.png'


def _logo_data_uri():
    if not LOGO_PATH.exists():
        return ''
    encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode('ascii')
    return f'data:image/png;base64,{encoded}'


def render_certificate_pdf(certificate):
    """Renders the certificate HTML template to PDF bytes via WeasyPrint.
    Imported lazily so the rest of the app still loads if the dependency is missing."""
    from weasyprint import HTML

    verify_url = f'{settings.FRONTEND_URL}/certificates/{certificate.verification_id}'
    html_string = render_to_string('certificates/certificate.html', {
        'student_name': certificate.user.get_full_name() or certificate.user.email,
        'cohort': certificate.cohort,
        'certificate': certificate,
        'verify_url': verify_url,
        'logo_data_uri': _logo_data_uri(),
    })
    return HTML(string=html_string).write_pdf()
