// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router";
import { AnimatePresence, motion } from "motion/react";
import { Bell, CheckCheck, Loader2, MessageSquare, Settings } from "lucide-react";
import { api, type NotificationItem } from "~/lib/api";
import { useAuth } from "~/lib/auth";
import { cn, formatRelativeTime } from "~/lib/utils";

const POLL_INTERVAL_MS = 60_000;

function NotificationRow({
  item,
  onSelect,
}: {
  item: NotificationItem;
  onSelect: (item: NotificationItem) => void;
}) {
  return (
    <button
      type="button"
      role="menuitem"
      onClick={() => onSelect(item)}
      className={cn(
        "w-full text-left px-4 py-3 flex items-start gap-3 transition-colors hover:bg-surface-2 focus:outline-none focus:bg-surface-2",
        !item.isRead && "bg-primary/5",
      )}
    >
      <div className="mt-0.5 w-8 h-8 rounded-full bg-surface-2 border border-border flex items-center justify-center shrink-0">
        <MessageSquare className="w-4 h-4 text-primary" />
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between gap-2">
          <p className={cn("text-sm leading-snug text-foreground", !item.isRead && "font-semibold")}>
            {item.title}
          </p>
          {!item.isRead && (
            <span
              aria-label="Unread"
              className="w-2 h-2 rounded-full bg-primary shrink-0 mt-1.5"
            />
          )}
        </div>
        {item.body && (
          <p className="text-xs text-muted line-clamp-2 mt-1">{item.body}</p>
        )}
        <p className="text-[11px] text-muted mt-1.5">
          {formatRelativeTime(item.createdAt)}
        </p>
      </div>
    </button>
  );
}

export function NotificationBell() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const containerRef = useRef<HTMLDivElement>(null);

  const [isOpen, setIsOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [isLoadingList, setIsLoadingList] = useState(false);
  const [isMarkingAll, setIsMarkingAll] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  const fetchUnreadCount = useCallback(async () => {
    if (!isAuthenticated) return;
    try {
      const res = await api.getUnreadNotificationCount();
      setUnreadCount(res.unreadCount);
    } catch {
      return;
    }
  }, [isAuthenticated]);

  const fetchNotifications = useCallback(async () => {
    if (!isAuthenticated) return;
    setIsLoadingList(true);
    setLoadError(null);
    try {
      const res = await api.getNotifications({ limit: 15 });
      setNotifications(res.notifications);
      setUnreadCount(res.unreadCount);
    } catch {
      setLoadError("Could not load notifications.");
    } finally {
      setIsLoadingList(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    if (!isAuthenticated) {
      setUnreadCount(0);
      setNotifications([]);
      return;
    }
    fetchUnreadCount();
    const timer = window.setInterval(fetchUnreadCount, POLL_INTERVAL_MS);
    return () => window.clearInterval(timer);
  }, [isAuthenticated, fetchUnreadCount]);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setIsOpen(false);
    };
    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  if (authLoading || !isAuthenticated) {
    return null;
  }

  const handleToggle = () => {
    const nextOpen = !isOpen;
    setIsOpen(nextOpen);
    if (nextOpen) fetchNotifications();
  };

  const handleItemClick = async (item: NotificationItem) => {
    if (!item.isRead) {
      setNotifications((prev) =>
        prev.map((n) => (n.id === item.id ? { ...n, isRead: true } : n)),
      );
      setUnreadCount((prev) => Math.max(0, prev - 1));
      try {
        const res = await api.markNotificationRead(item.id);
        setUnreadCount(res.unreadCount);
      } catch {
        setNotifications((prev) =>
          prev.map((n) => (n.id === item.id ? { ...n, isRead: false } : n)),
        );
      }
    }
    setIsOpen(false);
    if (item.link) navigate(item.link);
  };

  const handleMarkAllRead = async () => {
    if (unreadCount === 0 || isMarkingAll) return;
    setIsMarkingAll(true);
    try {
      const res = await api.markAllNotificationsRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, isRead: true })));
      setUnreadCount(res.unreadCount);
    } finally {
      setIsMarkingAll(false);
    }
  };

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={handleToggle}
        aria-expanded={isOpen}
        aria-haspopup="menu"
        aria-label={unreadCount > 0 ? `Notifications (${unreadCount} unread)` : "Notifications"}
        className={cn(
          "relative w-9 h-9 flex items-center justify-center rounded-xl",
          "text-muted hover:text-foreground hover:bg-surface-2",
          "transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary",
        )}
      >
        <Bell className="w-4 h-4" />
        {unreadCount > 0 && (
          <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 rounded-full bg-primary text-white text-[10px] font-bold flex items-center justify-center leading-none">
            {unreadCount > 99 ? "99+" : unreadCount}
          </span>
        )}
      </button>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            role="menu"
            aria-label="Notifications panel"
            initial={{ opacity: 0, y: 6, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 6, scale: 0.98 }}
            transition={{ duration: 0.15, ease: "easeOut" }}
            className="absolute right-0 mt-2 w-80 sm:w-96 rounded-2xl bg-card border border-border shadow-2xl overflow-hidden z-50"
          >
            <div className="flex items-center justify-between px-4 py-3 border-b border-border">
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-bold text-foreground">Notifications</h3>
                {unreadCount > 0 && (
                  <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-primary/15 text-primary">
                    {unreadCount} new
                  </span>
                )}
              </div>
              <div className="flex items-center gap-1">
                {unreadCount > 0 && (
                  <button
                    type="button"
                    onClick={handleMarkAllRead}
                    disabled={isMarkingAll}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs font-medium text-muted hover:text-foreground hover:bg-surface-2 transition-colors disabled:opacity-50"
                  >
                    <CheckCheck className="w-3.5 h-3.5" />
                    <span>Mark all read</span>
                  </button>
                )}
                <Link
                  to="/profile?tab=settings"
                  onClick={() => setIsOpen(false)}
                  aria-label="Notification preferences"
                  title="Notification preferences"
                  className="p-1.5 rounded-lg text-muted hover:text-foreground hover:bg-surface-2 transition-colors"
                >
                  <Settings className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>

            <div className="max-h-96 overflow-y-auto divide-y divide-border">
              {isLoadingList ? (
                <div className="flex items-center justify-center py-10 text-muted">
                  <Loader2 className="w-5 h-5 animate-spin" />
                </div>
              ) : loadError ? (
                <div className="px-4 py-8 text-center">
                  <p className="text-sm text-muted mb-2">{loadError}</p>
                  <button
                    type="button"
                    onClick={fetchNotifications}
                    className="text-xs font-semibold text-primary hover:underline"
                  >
                    Retry
                  </button>
                </div>
              ) : notifications.length === 0 ? (
                <div className="px-4 py-10 text-center">
                  <Bell className="w-7 h-7 text-muted mx-auto mb-2 opacity-60" />
                  <p className="text-sm font-medium text-foreground">You're all caught up</p>
                  <p className="text-xs text-muted mt-1">
                    Replies, reminders, and updates will show up here.
                  </p>
                </div>
              ) : (
                notifications.map((item) => (
                  <NotificationRow
                    key={item.id}
                    item={item}
                    onSelect={handleItemClick}
                  />
                ))
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
