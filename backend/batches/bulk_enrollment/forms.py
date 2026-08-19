"""
Forms — batches/bulk_enrollment/forms.py

A single Django Form for the CSV upload step.
File-level validation is delegated to csv_parser so the form stays thin.
"""

from django import forms


class BulkEnrollCSVForm(forms.Form):
    """
    Upload form for bulk enrollment CSV.

    The csv_parser module performs deep validation (size, encoding, headers).
    This form only enforces that a file was provided, keeping concerns separated.
    """

    csv_file = forms.FileField(
        label="CSV File",
        help_text=(
            "Upload a .csv file with columns: user, batch, assigned_by, notes (optional). "
            "Maximum file size: 10 MB."
        ),
    )

    def clean_csv_file(self):
        f = self.cleaned_data.get("csv_file")
        if f is None:
            raise forms.ValidationError("No file was uploaded.")

        name = getattr(f, "name", "") or ""
        if not name.lower().endswith(".csv"):
            raise forms.ValidationError(
                "Invalid file type. Only .csv files are accepted. "
                "Excel files (.xlsx, .xls) are not supported."
            )

        # Size pre-check (deep size + encoding validation happens in csv_parser)
        max_bytes = 10 * 1024 * 1024  # 10 MB
        if f.size > max_bytes:
            mb = f.size / (1024 * 1024)
            raise forms.ValidationError(
                f"File too large ({mb:.1f} MB). Maximum allowed size is 10 MB."
            )

        return f
