document.addEventListener('DOMContentLoaded', function() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');
  const toggleButton = document.getElementById('sidebarToggle');

  if (!sidebar || !overlay || !toggleButton) return;

  const openSidebar = () => {
    sidebar.classList.remove('-translate-x-full');
    overlay.classList.remove('hidden');
    overlay.classList.add('block');
  };

  const closeSidebar = () => {
    sidebar.classList.add('-translate-x-full');
    overlay.classList.remove('block');
    overlay.classList.add('hidden');
  };

  toggleButton.addEventListener('click', openSidebar);
  overlay.addEventListener('click', closeSidebar);
});
