// 文件頁的目錄：手機上預設收合，並標示目前讀到的章節。
// 沒有這支程式頁面也能正常閱讀，它只是加分項。
(function () {
  var toc = document.querySelector('.toc');
  if (!toc) return;

  var narrow = window.matchMedia('(max-width: 900px)');
  function sync() { toc.open = !narrow.matches; }
  sync();
  if (narrow.addEventListener) narrow.addEventListener('change', sync);
  else narrow.addListener(sync);

  toc.addEventListener('click', function (event) {
    if (narrow.matches && event.target.closest('a')) toc.open = false;
  });

  if (!('IntersectionObserver' in window)) return;

  var links = {};
  toc.querySelectorAll('a[href^="#"]').forEach(function (a) {
    links[a.getAttribute('href').slice(1)] = a;
  });

  var current = null;
  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      if (current) current.classList.remove('active');
      current = links[entry.target.id] || null;
      if (current) current.classList.add('active');
    });
  }, { rootMargin: '-18% 0px -72% 0px' });

  document.querySelectorAll('.prose section[id]').forEach(function (section) {
    observer.observe(section);
  });
})();
