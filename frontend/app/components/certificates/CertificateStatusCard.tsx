"use client";

import { useState } from "react";
import { Award, Download, Link as LinkIcon, Check } from "lucide-react";
import { Button } from "~/components/ui";
import { api, type CertificateStatusEntry } from "~/lib/api";
import { RequestCertificateModal } from "./RequestCertificateModal";

export function CertificateStatusCard({
  entry,
  onChanged,
}: {
  entry: CertificateStatusEntry;
  onChanged: () => void;
}) {
  const [showModal, setShowModal] = useState(false);
  const [copied, setCopied] = useState(false);

  const { certificate, request } = entry;

  if (certificate && !certificate.revoked) {
    const verifyUrl = `${typeof window !== "undefined" ? window.location.origin : ""}/certificates/${certificate.verificationId}`;
    return (
      <div className="mt-4 rounded-xl border border-amber-500/30 bg-amber-500/5 p-4 flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-2 min-w-0">
          <Award className="w-5 h-5 text-amber-500 shrink-0" />
          <div className="min-w-0">
            <p className="text-sm font-semibold text-foreground">Certificate issued</p>
            <p className="text-xs text-muted truncate">{certificate.certificateNumber}</p>
          </div>
        </div>
        <div className="flex gap-2 shrink-0">
          <Button
            variant="outline"
            className="text-xs px-3 py-1.5 h-auto gap-1"
            onClick={() => {
              navigator.clipboard.writeText(verifyUrl);
              setCopied(true);
              setTimeout(() => setCopied(false), 2000);
            }}
          >
            {copied ? <Check className="w-3.5 h-3.5" /> : <LinkIcon className="w-3.5 h-3.5" />}
            {copied ? "Copied" : "Copy Link"}
          </Button>
          <a href={api.getCertificateDownloadUrl(certificate.verificationId)} target="_blank" rel="noreferrer">
            <Button className="text-xs px-3 py-1.5 h-auto gap-1">
              <Download className="w-3.5 h-3.5" />
              Download
            </Button>
          </a>
        </div>
      </div>
    );
  }

  if (request && request.status === "pending") {
    const doneCount = request.stages.filter((s) => s.decision === "approved").length;
    return (
      <div className="mt-4 rounded-xl border border-border bg-surface-2 p-4">
        <div className="flex items-center justify-between gap-2 mb-2">
          <p className="text-sm font-semibold text-foreground">Certificate request pending</p>
          <span className="text-xs text-muted">
            {doneCount}/{request.stages.length} approved
          </span>
        </div>
        <div className="flex gap-2 flex-wrap">
          {request.stages.map((stage) => (
            <span
              key={stage.order}
              className={`text-[11px] px-2 py-1 rounded-full border ${
                stage.decision === "approved"
                  ? "border-emerald-500/40 text-emerald-500 bg-emerald-500/10"
                  : "border-border text-muted"
              }`}
            >
              {stage.name}
              {stage.decision === "approved" ? " ✓" : " — awaiting"}
            </span>
          ))}
        </div>
      </div>
    );
  }

  if (request && request.status === "approved") {
    return (
      <div className="mt-4 rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4">
        <div className="flex items-center gap-2 mb-2">
          <Award className="w-5 h-5 text-emerald-500 shrink-0" />
          <p className="text-sm font-semibold text-foreground">
            Approved — your certificate is being generated
          </p>
        </div>
        <div className="flex gap-2 flex-wrap">
          {request.stages.map((stage) => (
            <span
              key={stage.order}
              className="text-[11px] px-2 py-1 rounded-full border border-emerald-500/40 text-emerald-500 bg-emerald-500/10"
            >
              {stage.name} ✓
            </span>
          ))}
        </div>
      </div>
    );
  }

  if (request && request.status === "rejected") {
    return (
      <div className="mt-4 rounded-xl border border-red-500/30 bg-red-500/5 p-4">
        <p className="text-sm font-semibold text-foreground mb-1">Certificate request not approved</p>
        {request.rejectionReason && (
          <p className="text-xs text-muted mb-3">{request.rejectionReason}</p>
        )}
        <Button className="text-xs px-3 py-1.5 h-auto" onClick={() => setShowModal(true)}>
          Resubmit Request
        </Button>
        {showModal && (
          <RequestCertificateModal
            cohortSlug={entry.cohortSlug}
            cohortName={entry.cohortName}
            onClose={() => setShowModal(false)}
            onSuccess={() => {
              setShowModal(false);
              onChanged();
            }}
          />
        )}
      </div>
    );
  }

  if (entry.eligible) {
    return (
      <div className="mt-4 rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4 flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-2">
          <Award className="w-5 h-5 text-emerald-500 shrink-0" />
          <p className="text-sm font-semibold text-foreground">You're eligible for a certificate!</p>
        </div>
        <Button className="text-xs px-3 py-1.5 h-auto" onClick={() => setShowModal(true)}>
          Request Certificate
        </Button>
        {showModal && (
          <RequestCertificateModal
            cohortSlug={entry.cohortSlug}
            cohortName={entry.cohortName}
            onClose={() => setShowModal(false)}
            onSuccess={() => {
              setShowModal(false);
              onChanged();
            }}
          />
        )}
      </div>
    );
  }

  return null;
}
