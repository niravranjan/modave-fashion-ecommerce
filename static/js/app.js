/* MODAVÉ — Client Interactions (Mobile Menu, Newsletter, Cart Badge, PDP Variants) */

document.addEventListener("DOMContentLoaded", () => {
  // Mobile Navigation Drawer
  const menuBtn = document.getElementById("mobile-menu-toggle");
  const drawer = document.getElementById("mobile-drawer");
  if (menuBtn && drawer) {
    menuBtn.addEventListener("click", () => {
      const isOpen = drawer.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", String(isOpen));
    });
  }

  // Newsletter Form
  const newsletterForm = document.getElementById("newsletter-form");
  if (newsletterForm) {
    newsletterForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const emailInput = document.getElementById("newsletter-email");
      const msgEl = document.getElementById("newsletter-feedback");
      const submitBtn = newsletterForm.querySelector("button[type='submit']");
      if (!emailInput || !msgEl) return;

      submitBtn.disabled = true;
      msgEl.className = "alert alert-info";
      msgEl.textContent = "Submitting...";
      msgEl.style.display = "block";

      try {
        const res = await fetch("/api/newsletter", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email: emailInput.value }),
        });
        const data = await res.json();
        if (!res.ok) {
          msgEl.className = "alert alert-error";
          msgEl.textContent = data.error || "Unable to subscribe.";
        } else {
          msgEl.className = "alert alert-success";
          msgEl.textContent = data.message;
          if (data.created) emailInput.value = "";
        }
      } catch {
        msgEl.className = "alert alert-error";
        msgEl.textContent = "Network error. Please try again.";
      } finally {
        submitBtn.disabled = false;
      }
    });
  }
});

window.updateHeaderCartBadge = function updateHeaderCartBadge(count) {
  const badge = document.getElementById("header-cart-badge");
  if (!badge) return;
  badge.textContent = String(count);
  if (count > 0) {
    badge.classList.remove("hidden");
  } else {
    badge.classList.add("hidden");
  }
};
