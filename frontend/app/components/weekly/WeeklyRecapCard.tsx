import { forwardRef } from "react";
import { Calendar, ArrowRight } from "lucide-react";

interface Props {
  onClick: () => void;
}

export const WeeklyRecapCard = forwardRef<HTMLButtonElement, Props>(
  ({ onClick }, ref) => {
    return (
      <button
        ref={ref}
        type="button"
        onClick={onClick}
        className="group w-full text-left rounded-2xl border border-border bg-surface-1 p-5 transition-all duration-300 hover:scale-[1.02] hover:shadow-xl hover:shadow-primary/10 focus:outline-none focus:ring-2 focus:ring-primary/40"
      >
        <div className="flex items-center gap-2 mb-2">
          <Calendar className="w-4 h-4 text-blue-400 shrink-0" />
          <h3 className="text-sm font-semibold text-foreground">
            Weekly Learning Recap
          </h3>
        </div>
        <p className="text-xs text-muted mb-4">
          Your recap for this week is ready — see what you've accomplished.
        </p>
        <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-400">
          View Weekly Recap
          <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
        </span>
      </button>
    );
  },
);

WeeklyRecapCard.displayName = "WeeklyRecapCard";
