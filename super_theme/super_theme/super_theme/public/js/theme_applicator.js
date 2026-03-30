/**
 * Super Theme Applicator — injects theme CSS from bootinfo into <head>.
 *
 * The CSS comes via bootinfo.super_theme_css (set by boot.py).
 * This ensures the theme is always fresh after a theme switch,
 * unlike a static CSS file which gets browser-cached.
 *
 * Transition scoping: adds .theme-transitioning to <body> only during
 * active theme switches so color transitions don't fire on page load.
 *
 * Per-company override: if bootinfo.super_theme_company_overrides exists,
 * listens for company default changes and swaps theme CSS accordingly.
 */
(function () {
  const STYLE_ID = "super-theme-css";
  const TRANSITION_CLASS = "theme-transitioning";
  const TRANSITION_DURATION = 500; // ms — matches CSS 0.3s + buffer
  const SAFETY_TIMEOUT = 1000; // ms — guaranteed cleanup

  /** Track whether the initial theme has been applied (page load). */
  let initialApplyDone = false;

  /** Track the currently active preset key. */
  let currentPresetKey = null;

  /** Remove the transitioning class from body. */
  function removeTransitionClass() {
    document.body && document.body.classList.remove(TRANSITION_CLASS);
  }

  /**
   * Enable transitions temporarily during a theme switch.
   * Adds .theme-transitioning to <body>, removes after TRANSITION_DURATION.
   * Safety timeout at SAFETY_TIMEOUT guarantees removal even on failure.
   */
  function enableTransitions() {
    if (!document.body) return;
    document.body.classList.add(TRANSITION_CLASS);

    // Normal removal after transitions complete
    setTimeout(removeTransitionClass, TRANSITION_DURATION);
    // Safety net — always remove even if something goes wrong
    setTimeout(removeTransitionClass, SAFETY_TIMEOUT);
  }

  /**
   * Apply theme CSS to the page.
   * @param {string} css — the CSS string to inject
   * @param {boolean} isSwitch — true when called from a theme switch (not page load)
   */
  function applyCSS(css, isSwitch) {
    if (!css) return;

    // Enable transitions only for active theme switches, not initial page load
    if (isSwitch && initialApplyDone) {
      enableTransitions();
    }

    // Remove existing theme style if present
    let style = document.getElementById(STYLE_ID);
    if (style) {
      style.textContent = css;
    } else {
      style = document.createElement("style");
      style.id = STYLE_ID;
      style.textContent = css;
      document.head.appendChild(style);
    }

    initialApplyDone = true;
  }

  /**
   * Apply theme from bootinfo (page load / SPA navigation).
   * @param {boolean} isSwitch — true for active theme switch
   */
  function applyTheme(isSwitch) {
    const css = frappe.boot && frappe.boot.super_theme_css;
    if (!css) return;

    currentPresetKey = frappe.boot.super_theme_preset || null;
    applyCSS(css, isSwitch);
  }

  /**
   * Resolve the correct preset key for a given company using the overrides map.
   * @param {string} company — company name
   * @returns {string|null} — preset key or null (use global)
   */
  function resolvePresetForCompany(company) {
    var overrides = frappe.boot && frappe.boot.super_theme_company_overrides;
    if (!overrides || !company) return null;
    return overrides[company] || null;
  }

  /**
   * Handle company context switch: fetch and apply the correct theme CSS.
   * Called when the user changes their default company.
   * @param {string} company — the new company name
   */
  function onCompanySwitch(company) {
    if (!company) return;

    var targetPreset = resolvePresetForCompany(company);

    // If no override for this company, we need the global preset
    // If the target is the same as current, no action needed
    if (targetPreset && targetPreset === currentPresetKey) return;
    if (!targetPreset && !frappe.boot.super_theme_company_overrides) return;

    // Fetch CSS for the target company from server
    frappe.call({
      method: "super_theme.super_theme.boot.get_theme_css_for_company",
      args: { company: company },
      async: true,
      callback: function (r) {
        if (!r || !r.message) return;
        var result = r.message;
        if (result.css) {
          currentPresetKey = result.preset_key;
          // Update bootinfo so subsequent SPA navigations use the right CSS
          frappe.boot.super_theme_css = result.css;
          frappe.boot.super_theme_preset = result.preset_key;
          applyCSS(result.css, true);
        }
      },
    });
  }

  // Apply on page load (no transitions)
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      applyTheme(false);
    });
  } else {
    applyTheme(false);
  }

  // Re-apply after Frappe route change (SPA navigation) — no transitions
  if (typeof frappe !== "undefined") {
    $(document).on("page-change", function () {
      applyTheme(false);
    });

    // Listen for company default changes (Frappe's default switcher)
    // frappe.defaults triggers this event when user changes their default company
    $(document).on("change:default:Company", function (_e, company) {
      onCompanySwitch(company);
    });

    // Also hook into frappe.xcall for set_default which Frappe uses internally
    // when user picks a different company from the sidebar company switcher
    var _origSetDefault = frappe.defaults && frappe.defaults.set_default;
    if (_origSetDefault) {
      frappe.defaults.set_default = function (key, value) {
        var result = _origSetDefault.apply(this, arguments);
        if (key === "Company" && value) {
          onCompanySwitch(value);
        }
        return result;
      };
    }
  }

  // Expose for programmatic theme switching
  // Usage: window.SuperTheme.applyWithTransition() after updating frappe.boot.super_theme_css
  window.SuperTheme = {
    /** Re-apply current boot CSS with smooth transitions. */
    applyWithTransition: function () {
      applyTheme(true);
    },
    /** Inject arbitrary CSS with transitions (for live preview). */
    applyCSS: function (css) {
      if (!css) return;
      enableTransitions();
      var style = document.getElementById(STYLE_ID);
      if (style) {
        style.textContent = css;
      } else {
        style = document.createElement("style");
        style.id = STYLE_ID;
        style.textContent = css;
        document.head.appendChild(style);
      }
    },
    /** Switch theme for a specific company (programmatic). */
    switchCompany: function (company) {
      onCompanySwitch(company);
    },
    /** Get the currently active preset key. */
    getCurrentPreset: function () {
      return currentPresetKey;
    },
  };
})();
