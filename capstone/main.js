window.onscroll = function() {myFunction()};

// Get the navbar
var navbar = document.getElementById("navbar");

// Get the offset position of the navbar
var sticky = navbar.offsetTop;

// Add the sticky class to the navbar when you reach its scroll position. Remove "sticky" when you leave the scroll position
function myFunction() {
  if (window.pageYOffset >= sticky) {
    navbar.classList.add("sticky")
  } else {
    navbar.classList.remove("sticky");
  }
}

// Course Description tracks: vertical tabs. Without JavaScript every track stays visible.
(function () {
  var list = document.querySelector('.track-tabs');
  if (!list) return;
  var tabs = Array.prototype.slice.call(list.querySelectorAll('[role="tab"]'));

  function select(tab, focus) {
    tabs.forEach(function (t) {
      var on = t === tab;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.setAttribute('tabindex', on ? '0' : '-1');
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
    });
    if (focus) tab.focus();
  }

  function fromHash() {
    var id = window.location.hash.slice(1);
    return tabs.filter(function (t) { return t.getAttribute('aria-controls') === id; })[0] || tabs[0];
  }

  tabs.forEach(function (tab, i) {
    tab.addEventListener('click', function (ev) {
      ev.preventDefault();
      select(tab, false);
      history.replaceState(null, '', i === 0 ? window.location.pathname : '#' + tab.getAttribute('aria-controls'));
    });
    tab.addEventListener('keydown', function (ev) {
      var k = ev.key, n = tabs.length, j = null;
      if (k === 'ArrowDown' || k === 'ArrowRight') j = (i + 1) % n;
      else if (k === 'ArrowUp' || k === 'ArrowLeft') j = (i - 1 + n) % n;
      else if (k === 'Home') j = 0;
      else if (k === 'End') j = n - 1;
      if (j === null) return;
      ev.preventDefault();
      tabs[j].click();
      tabs[j].focus();
    });
  });

  window.addEventListener('hashchange', function () { select(fromHash(), false); });
  select(fromHash(), false);
})();
