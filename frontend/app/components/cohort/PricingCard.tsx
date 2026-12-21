// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
import { Check, Star } from "lucide-react";
import { Button, Badge } from "~/components/ui";
import { cn } from "~/lib/utils";
import type { PricingPlan } from "~/lib/api";

export function PricingCard({ plan, isSelected, onSelect, onEnroll }: { plan: PricingPlan; isSelected: boolean; onSelect: () => void; onEnroll: () => void }) {
  const isUpfront = plan.id === "upfront";
  const isMonthly = plan.id === "monthly";
  const isTrial = plan.id === "trial";

  return (
    <div
      onClick={onSelect}
      className={cn(
        "relative bg-card border-2 rounded-2xl transition-all duration-300 cursor-pointer",
        isSelected
          ? "border-primary shadow-lg shadow-primary/20 ring-2 ring-primary/20"
          : "border-border hover:border-primary/50 hover:shadow-lg"
      )}
    >
      {/* Recommended badge */}
      {isUpfront && (
        <div className="absolute -top-3 left-1/2 -translate-x-1/2 z-10">
          <div className="flex items-center gap-1.5 bg-primary text-primary-foreground px-4 py-1.5 rounded-full text-sm font-semibold shadow-lg">
            <Star className="w-3.5 h-3.5 fill-current" />
            Best Value
          </div>
        </div>
      )}

      <div className="p-6 pt-8">
        {/* Badge */}
        <div className="text-center mb-4">
          <Badge variant={isUpfront ? "primary" : isTrial ? "success" : "warning"} className="mb-4">
            {plan.badge}
          </Badge>
          <h3 className="text-xl font-bold text-foreground">{plan.name}</h3>
        </div>

        {/* Price */}
        <div className="text-center py-6 border-y border-border my-4">
          {plan.originalPrice ? (
            <div className="mb-1">
              <span className="text-xs text-muted">Regular </span>
              <span className="text-muted line-through text-lg">₹{plan.originalPrice.toLocaleString()}</span>
            </div>
          ) : (
            <p className="text-lg mb-1">&nbsp;</p>
          )}
          <div className="flex items-baseline justify-center gap-1">
            <span className="text-4xl font-bold text-foreground">₹{(plan.price || plan.pricePerMonth)?.toLocaleString()}</span>
            {isMonthly && <span className="text-muted">/month</span>}
          </div>
          <p className="text-sm text-muted mt-2">+ 18% GST</p>
        </div>

        {/* Total */}
        <div className={cn(
          "rounded-xl p-4 mb-4",
          isSelected ? "bg-primary/10" : "bg-surface-1"
        )}>
          <div className="flex justify-between items-center gap-2">
            <span className="text-muted text-sm">{plan.description}</span>
            <span className="text-xl font-bold text-foreground whitespace-nowrap">₹{plan.total.toLocaleString()}</span>
          </div>
        </div>

        {/* Enroll Button */}
        <Button
          onClick={(e) => {
            e.stopPropagation();
            onEnroll();
          }}
          className="w-full"
          variant={isSelected ? "primary" : "outline"}
        >
          {isTrial ? "Start Trial" : "Enroll Now"}
        </Button>

        {/* Guarantee/Refund info */}
        <div className="mt-4 pt-4 border-t border-border">
          {isTrial ? (
            <p className="text-xs text-muted text-center">
              Limited content access • Non-refundable
            </p>
          ) : (
            <div className="flex items-center justify-center gap-1.5 text-success">
              <Check className="w-4 h-4" />
              <span className="text-xs font-medium">7-day full refund guarantee</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

