const BOT_PYTHON = process.env.BOT_PYTHON || "/home/ubuntu/prc/foxy/venv/bin/python3";

module.exports = {
  apps: [
    {
      name: "Kumiho-Bot",
      script: "main.py",
      interpreter: BOT_PYTHON,
      watch: false,
      cwd: ".",
      env: {
        NODE_ENV: "production",
      }
    },
    {
      name: "Kumiho-API",
      script: "main.py",
      interpreter: BOT_PYTHON,
      watch: false,
      cwd: "./web/api",
      env: {
        NODE_ENV: "production",
      }
    },
    {
      name: "Kumiho-Dashboard",
      script: "./node_modules/vite/bin/vite.js",
      args: "--host 0.0.0.0",
      watch: false,
      cwd: "./web/dashboard",
      env: {
        NODE_ENV: "production",
      }
    }
  ]
};
