// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useEffect, useState, type FormEvent } from "react";
import { ShieldAlert, Mail } from "lucide-react";
import { Modal, Button } from "~/components/ui";
import { api, ApiError } from "~/lib/api";
import { useToast } from "~/lib/toast";
import { getDeviceIdentity } from "~/lib/device";
import { AnalyticsEvent, track } from "~/lib/analytics";

interface DeviceBlockedModalProps {
  isOpen: boolean;
  onClose: () => void;
  supportEmail: string;
  canSubmitTransferRequest: boolean;
  transferTicket: string;
}

export function DeviceBlockedModal({
  isOpen,
  onClose,
  supportEmail,
  canSubmitTransferRequest,
  transferTicket,
}: DeviceBlockedModalProps) {
  const toast = useToast();
  const [reason, setReason] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    if (isOpen) track(AnalyticsEvent.DEVICE_BLOCKED_SHOWN, { can_submit_transfer: canSubmitTransferRequest });
  }, [isOpen]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      const { deviceUuid, fingerprintHash } = await getDeviceIdentity();
      await api.submitDeviceTransferRequest({
        transferTicket,
        reason,
        deviceUuid,
        fingerprintHash,
      });
      setSubmitted(true);
      toast.success("Request submitted. Our team will review it shortly.");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Couldn't submit request. Try again.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} ariaLabel="Device Already Registered" size="sm">
      <div className="text-center mb-6">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-red-500/10" aria-hidden="true">
          <ShieldAlert className="h-6 w-6 text-red-500" />
        </div>
        <h2 className="text-lg font-bold text-foreground mb-2">Device Already Registered</h2>
        <p className="text-sm text-muted leading-relaxed">
          Your account is already registered on another device. AlgoUniversity accounts are
          limited to one device for security reasons.
        </p>
      </div>

      <div className="mb-5 rounded-xl bg-surface-2 border border-border px-4 py-4 text-sm text-foreground">
        <p className="leading-relaxed">
          To access your account on this device, please email us to get your current device
          deregistered and re-register this device:
        </p>
        <a
          href={`mailto:${supportEmail}?subject=Device%20Deregistration%20Request`}
          className="mt-3 flex items-center gap-2 text-primary hover:underline font-medium"
        >
          <Mail className="h-4 w-4 shrink-0" />
          {supportEmail}
        </a>
      </div>

      {submitted ? (
        <div className="rounded-xl bg-green-500/10 border border-green-500/20 px-4 py-3 text-center">
          <p className="text-sm text-green-400">
            Transfer request submitted. Our team will review it and get back to you shortly.
          </p>
        </div>
      ) : canSubmitTransferRequest ? (
        <>
          <p className="text-xs text-muted text-center mb-3">
            Or submit a self-service transfer request:
          </p>
          <form onSubmit={handleSubmit} className="space-y-3">
            <textarea
              className="w-full px-4 py-3 rounded-xl bg-surface-2 border border-border text-foreground placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-all duration-200 resize-none text-sm"
              rows={3}
              placeholder="Briefly explain why you need to switch devices (e.g. new laptop, old device lost or damaged)..."
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              required
              minLength={5}
            />
            <Button type="submit" className="w-full" loading={isLoading} variant="outline">
              Submit transfer request
            </Button>
          </form>
        </>
      ) : (
        <div className="rounded-xl bg-surface-2 border border-border px-4 py-3 text-center">
          <p className="text-sm text-muted">
            You already have a transfer request pending review. We'll notify you once it's approved.
          </p>
        </div>
      )}
    </Modal>
  );
}
