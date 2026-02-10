document.addEventListener("DOMContentLoaded", () => {
  const sidebar = document.getElementById("crmSidebar");
  const btn1 = document.getElementById("btnSidebarToggle");
  const btn2 = document.getElementById("btnSidebarToggleTop");

  function toggleSidebar() {
    if (!sidebar) return;
    sidebar.classList.toggle("open");
  }

  if (btn1) btn1.addEventListener("click", toggleSidebar);
  if (btn2) btn2.addEventListener("click", toggleSidebar);

  // Fecha clicando fora (mobile)
  document.addEventListener("click", (e) => {
    if (!sidebar) return;
    const isMobile = window.matchMedia("(max-width: 991px)").matches;
    if (!isMobile) return;

    const clickedInside = sidebar.contains(e.target) || (btn1 && btn1.contains(e.target)) || (btn2 && btn2.contains(e.target));
    if (!clickedInside && sidebar.classList.contains("open")) {
      sidebar.classList.remove("open");
    }
  });
});
