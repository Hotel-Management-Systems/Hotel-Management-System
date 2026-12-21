// سكريبت التفاعلات العام لنظام الفندق HMS (تبديل الثيم، السلايدر، والظهور التدريجي)
document.addEventListener('DOMContentLoaded', function () {
  // 1. تبديل الوضع الفاتح والداكن وحفظ الاختيار في المتصفح
  const root = document.documentElement;
  const themeBtn = document.getElementById('themeToggleBtn');
  const savedTheme = localStorage.getItem('hms-theme') || 'light';
  root.setAttribute('data-theme', savedTheme);
  root.setAttribute('data-bs-theme', savedTheme); // تفعيل وضع Bootstrap 5.3 الداكن/الفاتح تلقائياً
  updateThemeIcon(savedTheme);

  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      const current = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', current);
      root.setAttribute('data-bs-theme', current);
      localStorage.setItem('hms-theme', current);
      updateThemeIcon(current);
    });
  }

  function updateThemeIcon(theme) {
    if (!themeBtn) return;
    const icon = themeBtn.querySelector('i');
    if (icon) {
      icon.className = theme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
    }
    themeBtn.setAttribute('aria-label', theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode');
  }

  // 2. سلايدر الصور الرئيسي في الصفحة الرئيسية
  const slides = document.querySelectorAll('.hms-hero-slide');
  if (slides.length > 1) {
    let idx = 0;
    setInterval(() => {
      slides[idx].classList.remove('active');
      idx = (idx + 1) % slides.length;
      slides[idx].classList.add('active');
    }, 5500);
  }

  // 3. إظهار العناصر بنعومة عند التمرير (IntersectionObserver)
  const reveals = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    const obs = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
          obs.unobserve(entry.target);
        }
      });
    }, { threshold: 0.1 });
    reveals.forEach((el) => obs.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add('visible'));
  }

  // 4. تفعيل Flatpickr لحقول التواريخ لو المكتبة محملة
  if (typeof flatpickr !== 'undefined') {
    flatpickr('.hms-date-picker', {
      dateFormat: 'Y-m-d',
      altInput: true,
      altFormat: 'd/m/Y',
      minDate: 'today',
      allowInput: true,
    });
  }
});
