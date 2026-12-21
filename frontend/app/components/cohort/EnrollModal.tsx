// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { useState, useEffect } from "react";
import { Link } from "react-router";
import { X, Loader2, CheckCircle, XCircle, Clock } from "lucide-react";
import { Button } from "~/components/ui";
import { cn } from "~/lib/utils";
import { api, type Cohort, type PricingPlan } from "~/lib/api";
import { AnalyticsEvent, track } from "~/lib/analytics";

type EnrollStatus = 'idle' | 'enrolling' | 'success' | 'failed';

interface EnrollModalProps {
  cohort: Cohort;
  selectedPlan: PricingPlan;
  user: { id: string; name: string; email: string; phone?: string; avatar?: string } | null;
  isAuthenticated: boolean;
  onAuthRequired: () => void;
  onClose: () => void;
}

export function EnrollModal({ cohort, selectedPlan, user, isAuthenticated, onAuthRequired, onClose }: EnrollModalProps) {
  const [status, setStatus] = useState<EnrollStatus>('idle');
  const [errorMessage, setErrorMessage] = useState("");

  const handleConfirm = async () => {
    if (!isAuthenticated || !user) {
      onAuthRequired();
      return;
    }

    const checkoutProps = {
      cohort_id: cohort.id,
      cohort_slug: cohort.slug,
      plan_id: selectedPlan.id,
      plan_name: selectedPlan.name,
    };
    track(AnalyticsEvent.CHECKOUT_STARTED, checkoutProps);
    setStatus('enrolling');
    setErrorMessage("");

    try {
      await api.createEnrollment({ cohortId: cohort.id, cohortSlug: cohort.slug });
      track(AnalyticsEvent.CHECKOUT_COMPLETED, checkoutProps);
      setStatus('success');
    } catch (error) {
      track(AnalyticsEvent.CHECKOUT_FAILED, { ...checkoutProps, stage: "enrollment" });
      setStatus('failed');
      setErrorMessage(error instanceof Error ? error.message : 'Enrollment failed. Please try again.');
    }
  };

  const modalCardBase = "max-w-md w-full bg-gradient-to-br from-gray-900 to-black rounded-2xl backdrop-blur-sm";
  const successGlow = "border border-green-500/30 shadow-[0_0_50px_rgba(34,197,94,0.2)]";
  const errorGlow = "border border-red-500/30 shadow-[0_0_50px_rgba(239,68,68,0.2)]";
  const primaryGlow = "border border-primary/30 shadow-[0_0_50px_rgba(168,85,247,0.2)]";

  if (status === 'success') {
    return (
      <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-4">
        <div className={cn(modalCardBase, successGlow)}>
          <div className="py-8 px-6 text-center">
            <div className="w-20 h-20 bg-green-500/20 rounded-full flex items-center justify-center mx-auto mb-6 ring-1 ring-green-500/30">
              <CheckCircle className="w-12 h-12 text-green-500" />
            </div>
            <h2 className="text-2xl font-bold mb-4 text-white">You're enrolled!</h2>
            <p className="text-gray-400 mb-6">Welcome to {cohort.name}!</p>
            <Button onClick={onClose} className="w-full">Continue</Button>
          </div>
        </div>
      </div>
    );
  }

  if (status === 'failed') {
    return (
      <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-4">
        <div className={cn(modalCardBase, errorGlow)}>
          <div className="py-8 px-6 text-center">
            <div className="w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-6 ring-1 bg-red-500/20 ring-red-500/30">
              <XCircle className="w-12 h-12 text-red-500" />
            </div>
            <h2 className="text-2xl font-bold mb-4 text-white">Enrollment Failed</h2>
            <p className="text-gray-400 mb-6">{errorMessage}</p>
            <div className="flex gap-4">
              <Button onClick={onClose} variant="secondary" className="flex-1">Cancel</Button>
              <Button onClick={() => setStatus('idle')} className="flex-1">Try Again</Button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (status === 'enrolling') {
    return (
      <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-4">
        <div className={cn(modalCardBase, primaryGlow)}>
          <div className="py-8 px-6 text-center">
            <div className="w-20 h-20 bg-primary/20 rounded-full flex items-center justify-center mx-auto mb-6 ring-1 ring-primary/30">
              <Loader2 className="w-12 h-12 text-primary animate-spin" />
            </div>
            <h2 className="text-2xl font-bold mb-4 text-white">Enrolling...</h2>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-start sm:items-center justify-center z-50 p-4 overflow-y-auto">
      <div className={cn("max-w-lg w-full bg-gradient-to-br from-gray-900 to-black rounded-2xl my-auto", primaryGlow)}>
        <div className="flex items-center justify-between p-6 border-b border-white/10">
          <h2 className="text-xl font-bold text-white">Confirm Enrollment</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-white transition" aria-label="Close">
            <X className="w-6 h-6" />
          </button>
        </div>
        <div className="p-6">
          <div className="flex items-start gap-4 mb-6 pb-6 border-b border-white/10">
            <img src={cohort.image} alt={cohort.name} className="w-20 h-14 object-cover rounded-lg ring-1 ring-white/10" />
            <div>
              <h3 className="font-semibold text-white">{cohort.name}</h3>
              <p className="text-sm text-gray-400">{cohort.duration}</p>
              <p className="text-sm text-gray-400">{selectedPlan.name}</p>
            </div>
          </div>
          {isAuthenticated && user ? (
            <div className="mb-6 space-y-2 text-sm">
              <div className="flex justify-between gap-3">
                <span className="text-gray-400">Name</span>
                <span className="text-white text-right truncate">{user.name}</span>
              </div>
              <div className="flex justify-between gap-3">
                <span className="text-gray-400">Email</span>
                <span className="text-white text-right break-all">{user.email}</span>
              </div>
            </div>
          ) : (
            <div className="mb-6 bg-white/5 rounded-xl p-4 text-center border border-white/10">
              <p className="text-sm text-gray-300">Sign in to enroll</p>
            </div>
          )}
          <Button onClick={handleConfirm} className="w-full" size="lg" glow>
            {isAuthenticated ? 'Confirm Enrollment' : 'Sign In & Enroll'}
          </Button>
          <p className="text-xs text-gray-500 text-center mt-4">
            By proceeding, you agree to our Terms of Service and Privacy Policy.
          </p>
        </div>
      </div>
    </div>
  );
}
