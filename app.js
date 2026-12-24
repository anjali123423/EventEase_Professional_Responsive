document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".flash").forEach(el => {
    setTimeout(() => { el.style.opacity = "0"; el.style.transform = "translateY(-5px)"; }, 4200);
    setTimeout(() => el.remove(), 4800);
  });
});
