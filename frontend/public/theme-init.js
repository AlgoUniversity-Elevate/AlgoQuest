
try {
  var t = localStorage.getItem('algoquest-theme');
  var m = localStorage.getItem('algoquest-color-mode');
  if (t) document.documentElement.setAttribute('data-theme', t);
  if (m) document.documentElement.setAttribute('data-color-mode', m);
} catch (e) {}
