// Entry point for the published viewer only. Benchmarks use the original player.
const poster = document.getElementById('world-poster');
function still(message) {
  poster.querySelector('h1').textContent = message;
  if (!poster.querySelector('img')) {
    const frame = poster.querySelector('template');
    if (frame) frame.replaceWith(frame.content.cloneNode(true));
  }
  poster.hidden = false;
}

start().then(
  () => {
    const canvas = document.querySelector('canvas');
    poster.hidden = true;
    canvas.addEventListener('webglcontextlost', () => still('The graphics connection was lost'));
    canvas.addEventListener('webglcontextrestored', () => {
      poster.hidden = true;
    });
  },
  () => still('The 3D player could not start'),
);
