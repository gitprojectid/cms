/* College ERP - shared front-end behaviour */
(function () {
  "use strict";

  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";

  // Sidebar toggle (mobile)
  const toggle = document.getElementById("sidebarToggle");
  if (toggle) {
    toggle.addEventListener("click", () => {
      document.getElementById("sidebar").classList.toggle("open");
    });
  }

  // Theme toggle - persisted per user preference via profile
  const themeBtn = document.getElementById("themeToggle");
  const root = document.documentElement;
  const saved = localStorage.getItem("erp-theme");
  if (saved) root.setAttribute("data-bs-theme", saved);
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const next = root.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-bs-theme", next);
      localStorage.setItem("erp-theme", next);
    });
  }

  // Highlight the active sidebar link
  const here = window.location.pathname;
  document.querySelectorAll(".sidebar .nav-link").forEach((a) => {
    if (a.getAttribute("href") && here.startsWith(a.getAttribute("href")) && a.getAttribute("href") !== "/") {
      a.classList.add("active");
    }
  });

  // Auto-init DataTables on opt-in tables
  if (window.jQuery && jQuery.fn.dataTable) {
    jQuery("table[data-datatable]").each(function () {
      jQuery(this).DataTable({
        pageLength: 20,
        lengthMenu: [10, 20, 50, 100],
        order: [],
        language: { search: "", searchPlaceholder: "Search…" },
      });
    });
  }

  // Confirm destructive actions
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      if (!window.confirm(form.dataset.confirm)) e.preventDefault();
    });
  });

  // CSRF for fetch helpers
  window.erpFetch = function (url, options) {
    options = options || {};
    options.headers = Object.assign(
      { "X-CSRF-Token": csrf, "Content-Type": "application/json" },
      options.headers || {}
    );
    return fetch(url, options);
  };

  // Print buttons
  document.querySelectorAll("[data-print]").forEach((btn) => {
    btn.addEventListener("click", () => window.print());
  });

  // Simple sparkline/bar helper used by dashboards
  window.erpChart = function (canvasId, type, labels, values, label, colors) {
    const el = document.getElementById(canvasId);
    if (!el) return null;
    return new Chart(el, {
      type: type,
      data: {
        labels: labels,
        datasets: [{
          label: label || "",
          data: values,
          backgroundColor: colors || "rgba(30,58,138,.65)",
          borderColor: "rgba(30,58,138,1)",
          borderWidth: type === "line" ? 2 : 1,
          tension: 0.3,
          fill: type === "line",
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: type === "doughnut" || type === "pie" ? {} : { y: { beginAtZero: true } },
      },
    });
  };
})();
