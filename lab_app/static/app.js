(() => {
  const $ = (id) => document.getElementById(id);

  // Theme management
  const savedTheme = localStorage.getItem("calclab-theme") || "light";
  document.documentElement.setAttribute("data-theme", savedTheme);
  $("themeBtn").addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("calclab-theme", next);
  });

  // Mobile drawer
  const sidebar = $("sidebar");
  const backdrop = $("drawerBackdrop");
  const closeDrawer = () => {
    sidebar.classList.remove("open");
    backdrop.classList.remove("open");
  };
  $("menuBtn").addEventListener("click", () => {
    sidebar.classList.toggle("open");
    backdrop.classList.toggle("open");
  });
  backdrop.addEventListener("click", closeDrawer);

  // Register PWA service worker if supported
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  // Navigation
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      $("panel-" + btn.dataset.panel).classList.add("active");
      $("topbarTitle").textContent = btn.textContent;
      closeDrawer();
    });
  });

  // Sub-tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const grp = btn.dataset.group;
      document.querySelectorAll(`.tab-btn[data-group="${grp}"]`).forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(`[data-group-box="${grp}"]`).forEach((box) => (box.style.display = "none"));
      btn.classList.add("active");
      $(btn.dataset.subtab).style.display = "block";
    });
  });

  // Presets
  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const kind = chip.dataset.preset;
      if (kind === "lim") {
        $("lim-expr").value = chip.dataset.expr;
        $("lim-pt").value = chip.dataset.pt;
        runLimits();
      } else if (kind === "diff") {
        $("diff-expr").value = chip.dataset.expr;
        runDiff();
      } else if (kind === "int") {
        $("int-expr").value = chip.dataset.expr;
        $("int-a").value = chip.dataset.a;
        $("int-b").value = chip.dataset.b;
        $("int-pv").checked = chip.dataset.pv === "1";
        runInteg();
      } else if (kind === "ser") {
        $("ser-term").value = chip.dataset.term;
        runSeries();
      }
    });
  });

  // Helpers
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function renderMathHtml(latex) {
    if (window.katex && typeof window.katex.renderToString === "function") {
      try {
        return `<div class="math-box">${window.katex.renderToString(latex, { displayMode: true, throwOnError: false })}</div>`;
      } catch (_) {}
    }
    return `<div class="math-box"><code>${escapeHtml(latex)}</code></div>`;
  }

  function renderMetrics(items) {
    return `<div class="metrics-grid">${items
      .map(
        ([label, val]) =>
          `<div class="metric"><div class="metric-label">${escapeHtml(label)}</div><div class="metric-value">${escapeHtml(val)}</div></div>`
      )
      .join("")}</div>`;
  }

  function renderPlot(uri, filename) {
    if (!uri) return "";
    return `<div class="plot-wrap">
      <img src="${uri}" alt="Computed mathematical plot" />
      <div class="plot-actions"><a class="icon-btn" href="${uri}" download="${filename}" style="text-decoration:none">Download PNG</a></div>
    </div>`;
  }

  async function apiPost(url, body) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  }

  function showErr(el, err) {
    el.innerHTML = `<div class="alert error">${escapeHtml(err.message || err)}</div>`;
  }

  // Health & OS info
  fetch("/api/health")
    .then((r) => r.json())
    .then((h) => {
      $("osBadge").textContent = `${h.platform.os} • Python ${h.platform.python}`;
      $("sysInfo").innerHTML = `OS: <strong>${escapeHtml(h.platform.os)} (${escapeHtml(h.platform.machine)})</strong><br/>SymPy ${escapeHtml(h.packages.sympy)} • NumPy ${escapeHtml(h.packages.numpy)}`;
    })
    .catch(() => {});

  // 1. Limits
  async function runLimits() {
    const out = $("lim-out");
    out.innerHTML = `<div class="card">Computing...</div>`;
    try {
      const d = await apiPost("/api/limits", { expression: $("lim-expr").value, point: $("lim-pt").value });
      out.innerHTML = `<div class="card">
        ${renderMetrics([
          ["Classification", d.classification],
          ["Left Limit", d.left_limit],
          ["Right Limit", d.right_limit],
          ["Two-Sided Limit", d.two_sided_limit],
        ])}
        ${renderMathHtml(d.latex)}
        ${renderPlot(d.plot, "limit_plot.png")}
      </div>`;
    } catch (e) { showErr(out, e); }
  }
  $("lim-run").addEventListener("click", runLimits);

  // 2. Differentiation
  async function runDiff() {
    const out = $("diff-out");
    out.innerHTML = `<div class="card">Computing...</div>`;
    try {
      const d = await apiPost("/api/differentiation", {
        expression: $("diff-expr").value,
        x_min: parseFloat($("diff-xmin").value),
        x_max: parseFloat($("diff-xmax").value),
      });
      const tableHtml = d.critical_points.length
        ? `<table class="data-table"><thead><tr><th>x</th><th>f(x)</th><th>f''(x)</th><th>Classification</th></tr></thead><tbody>${d.critical_points
            .map((c) => `<tr><td>${escapeHtml(c.x)}</td><td>${escapeHtml(c.f_x)}</td><td>${escapeHtml(c.f_dd_x)}</td><td>${escapeHtml(c.type)}</td></tr>`)
            .join("")}</tbody></table>`
        : `<div class="alert warn">No symbolic real critical points found.</div>`;
      out.innerHTML = `<div class="card">
        ${renderMathHtml(d.latex_d1)}
        ${renderMathHtml(d.latex_d2)}
        ${tableHtml}
        ${renderPlot(d.plot, "derivative_plot.png")}
      </div>`;
    } catch (e) { showErr(out, e); }
  }
  $("diff-run").addEventListener("click", runDiff);

  // 3. Integration
  async function runInteg() {
    const out = $("int-out");
    out.innerHTML = `<div class="card">Computing...</div>`;
    try {
      const d = await apiPost("/api/integration", {
        expression: $("int-expr").value,
        a: $("int-a").value,
        b: $("int-b").value,
        cauchy_pv: $("int-pv").checked,
      });
      const singHtml = d.interior_singularities.length
        ? `<div class="alert warn">Interior singularities detected and split: ${escapeHtml(d.interior_singularities.join(", "))}</div>`
        : "";
      out.innerHTML = `<div class="card">
        ${renderMetrics([
          ["Convergent", d.convergent ? "Yes" : "No"],
          ["Exact Value", d.value],
          ["Numerical", d.numerical !== null ? d.numerical.toPrecision(8) : "N/A"],
          ["Cauchy PV", d.cauchy_principal_value ? "Used" : "Standard"],
        ])}
        ${singHtml}
        ${renderMathHtml(d.latex)}
        ${renderPlot(d.plot, "integral_plot.png")}
      </div>`;
    } catch (e) { showErr(out, e); }
  }
  $("int-run").addEventListener("click", runInteg);

  // 4a. Taylor
  async function runTaylor() {
    const out = $("tay-out");
    out.innerHTML = `Computing...`;
    try {
      const d = await apiPost("/api/taylor", {
        expression: $("tay-expr").value,
        center: parseFloat($("tay-center").value),
        order: parseInt($("tay-order").value, 10),
        eval_point: parseFloat($("tay-eval").value),
      });
      out.innerHTML = `
        ${renderMetrics([
          ["Actual Error", d.actual_error.toExponential(3)],
          ["Lagrange Bound", d.lagrange_bound.toExponential(3)],
          ["Bound Certified", d.bound_holds ? "PASS" : "CHECK"],
        ])}
        ${renderMathHtml(d.latex)}
        ${renderPlot(d.plot, "taylor_plot.png")}`;
    } catch (e) { showErr(out, e); }
  }
  $("tay-run").addEventListener("click", runTaylor);

  // 4b. Series
  async function runSeries() {
    const out = $("ser-out");
    out.innerHTML = `Computing...`;
    try {
      const d = await apiPost("/api/series", {
        term: $("ser-term").value,
        start: parseInt($("ser-start").value, 10),
      });
      out.innerHTML = `
        ${renderMetrics([
          ["Classification", d.classification],
          ["Method", d.method],
          ["nth-Term Limit", d.nth_term_limit],
        ])}
        ${renderMathHtml(d.latex)}
        ${renderPlot(d.plot, "series_partial_sums.png")}`;
    } catch (e) { showErr(out, e); }
  }
  $("ser-run").addEventListener("click", runSeries);

  // 5. Multivariable & Vector
  $("mv-scalar-run").addEventListener("click", async () => {
    const out = $("mv-scalar-out");
    try {
      const d = await apiPost("/api/multivariable", { mode: "scalar", expression: $("mv-f").value });
      out.innerHTML = renderMathHtml(d.latex_grad) + renderMathHtml(d.latex_hessian) + renderMathHtml(d.latex_laplacian);
    } catch (e) { showErr(out, e); }
  });
  $("mv-vector-run").addEventListener("click", async () => {
    const out = $("mv-vector-out");
    try {
      const d = await apiPost("/api/multivariable", { mode: "vector", fx: $("mv-fx").value, fy: $("mv-fy").value, fz: $("mv-fz").value });
      out.innerHTML =
        renderMetrics([["Irrotational (curl=0)", d.is_irrotational ? "Yes" : "No"], ["Solenoidal (div=0)", d.is_solenoidal ? "Yes" : "No"]]) +
        renderMathHtml(d.latex_div) + renderMathHtml(d.latex_curl);
    } catch (e) { showErr(out, e); }
  });
  $("mv-frenet-run").addEventListener("click", async () => {
    const out = $("mv-frenet-out");
    try {
      const d = await apiPost("/api/multivariable", { mode: "frenet", rx: $("mv-rx").value, ry: $("mv-ry").value, rz: $("mv-rz").value });
      out.innerHTML = renderMathHtml(d.latex_curvature) + renderMathHtml(d.latex_torsion);
    } catch (e) { showErr(out, e); }
  });

  // 6. ODEs
  $("ode-stiff-run").addEventListener("click", async () => {
    const out = $("ode-stiff-out");
    try {
      const d = await apiPost("/api/ode", {
        mode: "stiff_benchmark",
        lambda: parseFloat($("ode-lam").value),
        stiff: $("ode-stiff-sel").value === "true",
      });
      out.innerHTML =
        renderMetrics([
          ["Solver", d.solver],
          ["Function Evals", d.nfev],
          ["Steps", d.steps],
          ["Terminal Error", d.terminal_error.toExponential(2)],
        ]) + renderMathHtml(d.latex) + renderPlot(d.plot, "ode_stiff.png");
    } catch (e) { showErr(out, e); }
  });
  $("ode-custom-run").addEventListener("click", async () => {
    const out = $("ode-custom-out");
    try {
      const d = await apiPost("/api/ode", {
        mode: "custom",
        rhs: $("ode-rhs").value,
        y0: parseFloat($("ode-y0").value),
        t0: parseFloat($("ode-t0").value),
        t1: parseFloat($("ode-t1").value),
        stiff: false,
      });
      out.innerHTML =
        renderMetrics([["Solver", d.solver], ["Function Evals", d.nfev], ["y(t1)", d.terminal_value.toPrecision(6)]]) +
        renderMathHtml(d.latex) + renderPlot(d.plot, "ode_custom.png");
    } catch (e) { showErr(out, e); }
  });

  // 7. Tensor & Variations
  $("tg-run").addEventListener("click", async () => {
    const out = $("tg-out");
    try {
      const d = await apiPost("/api/tensor", { preset: $("tg-preset").value });
      out.innerHTML =
        renderMetrics([["Manifold", d.name], ["Metric Compatibility (∇g=0)", d.metric_compatible ? "VERIFIED" : "FAILED"]]) +
        renderMathHtml(d.latex_metric) + renderMathHtml(d.latex_ricci) + renderMathHtml(d.latex_invariants);
    } catch (e) { showErr(out, e); }
  });
  $("var-run").addEventListener("click", async () => {
    const out = $("var-out");
    try {
      const d = await apiPost("/api/variations", { preset: $("var-preset").value });
      out.innerHTML =
        `<div class="alert ok">${escapeHtml(d.description)}</div>` +
        renderMathHtml(d.latex_lagrangian) +
        renderMathHtml(`\\text{Euler-Lagrange: } ${d.latex_el}`) +
        (d.latex_beltrami ? renderMathHtml(`\\text{Beltrami First Integral: } ${d.latex_beltrami} = C`) : "") +
        (d.latex_solution ? renderMathHtml(`\\text{Extremal Solution: } ${d.latex_solution}`) : "");
    } catch (e) { showErr(out, e); }
  });

  // 8. Numerical Methods
  $("num-cheb-run").addEventListener("click", async () => {
    const out = $("num-cheb-out");
    try {
      const d = await apiPost("/api/numerical", { mode: "chebyshev", degree: parseInt($("num-deg").value, 10) });
      out.innerHTML =
        renderMetrics([
          ["Uniform Max Error", d.uniform_max_error.toFixed(4)],
          ["Chebyshev Max Error", d.chebyshev_max_error.toFixed(4)],
          ["Error Reduction", `${d.improvement_factor}x`],
        ]) + renderPlot(d.plot, "chebyshev_vs_uniform.png");
    } catch (e) { showErr(out, e); }
  });
  $("num-stab-run").addEventListener("click", async () => {
    const out = $("num-stab-out");
    try {
      const d = await apiPost("/api/numerical", {
        mode: "stability",
        method: $("num-method").value,
        h: parseFloat($("num-h").value),
        lambda: parseFloat($("num-lam").value),
      });
      out.innerHTML =
        renderMetrics([
          ["Method", d.method.toUpperCase()],
          ["z = h·λ", d.z.toFixed(3)],
          ["|R(z)|", d.amplification.toFixed(4)],
          ["Status", d.stable ? "STABLE" : "UNSTABLE"],
        ]) + renderPlot(d.plot, "stability_region.png");
    } catch (e) { showErr(out, e); }
  });

  // 9. Verification & Benchmarks
  $("verify-run").addEventListener("click", async () => {
    const out = $("verify-out");
    out.innerHTML = `<div class="card">Running symbolic + numeric baselines and benchmarks...</div>`;
    try {
      const res = await fetch("/api/verification");
      const d = await res.json();
      const baseRows = d.baselines
        .map((r) => `<tr><td>${escapeHtml(r.name)}</td><td>${r.expected}</td><td>${r.actual}</td><td><strong>${r.passed ? "PASS" : "FAIL"}</strong></td></tr>`)
        .join("");
      const benchRows = d.benchmarks
        .map((r) => `<tr><td>${escapeHtml(r.suite)}</td><td>${escapeHtml(r.case)}</td><td>${r.elapsed_ms.toFixed(3)} ms</td><td>${escapeHtml(r.metric)}</td></tr>`)
        .join("");
      out.innerHTML = `<div class="card">
        <div class="alert ${d.all_passed ? "ok" : "error"}">Regression Suite Status: ${d.all_passed ? "ALL PASSED" : "FAILURE DETECTED"}</div>
        <h3>Symbolic + Numeric Identity Baselines</h3>
        <table class="data-table"><thead><tr><th>Case</th><th>Expected</th><th>Actual</th><th>Result</th></tr></thead><tbody>${baseRows}</tbody></table>
        <h3>Live Performance Benchmarks</h3>
        <table class="data-table"><thead><tr><th>Suite</th><th>Case</th><th>Elapsed</th><th>Metric</th></tr></thead><tbody>${benchRows}</tbody></table>
      </div>`;
    } catch (e) { showErr(out, e); }
  });

  // Auto-run default Limits view on initial load
  runLimits();
})();
