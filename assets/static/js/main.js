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

document.addEventListener('DOMContentLoaded', function() {
  const patientSearch = document.getElementById('patientSearch');
  const patientSelect = document.getElementById('id_paciente');
  const patientOptions = document.getElementById('patientOptions');

  if (!patientSearch || !patientSelect || !patientOptions) return;

  patientSelect.removeAttribute('required');
  const patientOptionElements = Array.from(patientOptions.querySelectorAll('.patient-option'));

  const selectedPatient = patientSelect.selectedOptions[0];
  if (selectedPatient && selectedPatient.value) {
    const selectedOption = patientOptionElements.find(function(option) {
      return option.dataset.patientId === selectedPatient.value;
    });
    if (selectedOption) {
      patientSearch.value = selectedOption.textContent.trim();
      patientSearch.setCustomValidity('');
    }
  }

  function renderPatients() {
    const searchValue = patientSearch.value.trim().toLowerCase();
    let visiblePatients = 0;

    patientOptionElements.forEach(function(option) {
      const matches = option.textContent.trim().toLowerCase().includes(searchValue);
      option.classList.toggle('hidden', !matches);
      visiblePatients += matches ? 1 : 0;
    });

    patientOptions.classList.toggle('hidden', visiblePatients === 0);
  }

  patientOptions.addEventListener('mousedown', function(event) {
    const option = event.target.closest('.patient-option');
    if (!option) return;

    event.preventDefault();
    event.stopPropagation();
    patientSearch.value = option.textContent.trim();
    patientSelect.value = option.dataset.patientId;
    patientSearch.setCustomValidity('');
    patientOptions.classList.add('hidden');
  });

  patientSearch.addEventListener('focus', function() {
    renderPatients();
  });
  patientSearch.addEventListener('input', function() {
    patientSelect.value = '';
    patientSearch.setCustomValidity('Seleccione un paciente de la lista.');
    renderPatients();
  });

  document.addEventListener('click', function(event) {
    if (!patientSearch.contains(event.target) && !patientOptions.contains(event.target)) {
      patientOptions.classList.add('hidden');
    }
  });
});
