"use client";

import { useEffect, useState } from "react";
import { useParams } from "react-router";
import { CheckCircle2, XCircle, Award } from "lucide-react";
import { Container, Section, Card, CardContent, Button } from "~/components/ui";
import { api, type PublicCertificateInfo } from "~/lib/api";

export function meta() {
  return [
    { title: "Verify Certificate - AlgoUniversity" },
    { name: "description", content: "Verify an AlgoUniversity completion certificate." },
  ];
}

export default function VerifyCertificate() {
  const { id } = useParams();
  const [cert, setCert] = useState<PublicCertificateInfo | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    api
      .verifyCertificate(id)
      .then(setCert)
      .catch(() => setError("Certificate not found."))
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <Section className="min-h-screen flex items-center">
      <Container className="max-w-lg">
        <Card>
          <CardContent className="p-8 text-center">
            {loading && <p className="text-muted">Verifying…</p>}

            {!loading && error && (
              <>
                <XCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
                <h1 className="text-lg font-semibold text-foreground mb-1">Certificate Not Found</h1>
                <p className="text-sm text-muted">This verification link is invalid.</p>
              </>
            )}

            {!loading && cert && cert.revoked && (
              <>
                <XCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
                <h1 className="text-lg font-semibold text-foreground mb-1">Certificate Revoked</h1>
                <p className="text-sm text-muted">
                  Certificate {cert.certificateNumber} has been revoked and is no longer valid.
                </p>
              </>
            )}

            {!loading && cert && !cert.revoked && (
              <>
                <CheckCircle2 className="w-12 h-12 text-emerald-500 mx-auto mb-4" />
                <h1 className="text-lg font-semibold text-foreground mb-1">Verified Certificate</h1>
                <p className="text-sm text-muted mb-6">This certificate is genuine and currently valid.</p>

                <div className="rounded-xl border border-border bg-surface-2 p-5 text-left space-y-3">
                  <div className="flex items-center gap-2 mb-1">
                    <Award className="w-4 h-4 text-amber-500" />
                    <span className="text-xs font-semibold text-muted uppercase tracking-wide">
                      {cert.certificateNumber}
                    </span>
                  </div>
                  <Row label="Student" value={cert.studentName} />
                  <Row label="Course" value={cert.cohortName} />
                  <Row
                    label="Issued"
                    value={new Date(cert.issuedAt).toLocaleDateString("en-US", {
                      year: "numeric",
                      month: "long",
                      day: "numeric",
                    })}
                  />
                </div>

                <a href={api.getCertificateDownloadUrl(id!)} target="_blank" rel="noreferrer">
                  <Button className="mt-6 w-full">Download PDF</Button>
                </a>
              </>
            )}
          </CardContent>
        </Card>
      </Container>
    </Section>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-xs text-muted">{label}</span>
      <span className="text-sm font-medium text-foreground">{value}</span>
    </div>
  );
}
