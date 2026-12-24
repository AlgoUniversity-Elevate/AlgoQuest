// Copyright 2026 AlgoUniversity YC S21
// SPDX-License-Identifier: Apache-2.0
// AlgoQuest - PM2 Configuration
//
// Commands:
//   pm2 start deploy/ecosystem.config.js
//   pm2 restart algoquest-frontend
//   pm2 stop algoquest-frontend
//   pm2 logs algoquest-frontend
//   pm2 save
//   pm2 startup

const fs = require("fs");
const path = require("path");

const appDir = process.env.APP_DIR || path.resolve(__dirname, "..");
const currentFrontend = path.join(appDir, "current", "frontend");
const frontendDir = fs.existsSync(currentFrontend)
  ? currentFrontend
  : path.resolve(__dirname, "..", "frontend");
const logDir = process.env.LOG_DIR || path.join(appDir, "shared", "logs");

module.exports = {
  apps: [
    {
      name: "algoquest-frontend",
      cwd: frontendDir,
      script: "npm",
      args: "start",
      interpreter: "none",
      env: {
        NODE_ENV: process.env.NODE_ENV || "production",
        PORT: process.env.PORT || 3000,
        INTERNAL_API_URL: process.env.INTERNAL_API_URL || "http://127.0.0.1:8000",
        SITE_URL: process.env.SITE_URL || "",
      },
      // Process management
      instances: 1, // Can increase for clustering
      exec_mode: "fork",
      autorestart: true,
      watch: false,
      max_memory_restart: "500M",
      // Logging
      log_file: path.join(logDir, "frontend-combined.log"),
      out_file: path.join(logDir, "frontend-out.log"),
      error_file: path.join(logDir, "frontend-error.log"),
      log_date_format: "YYYY-MM-DD HH:mm:ss Z",
      merge_logs: true,
      // Restart policy
      exp_backoff_restart_delay: 100,
      max_restarts: 10,
      restart_delay: 1000,
    },
  ],
};
