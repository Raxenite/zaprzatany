(() => {
  const reveal = async (image) => {
    if (!(image instanceof HTMLImageElement) || !image.complete) return;
    const preview = image.parentElement;
    if (!preview?.matches('.image-preview') || preview.dataset.imageState) return;

    if (image.naturalWidth && image.decode) {
      try {
        await image.decode();
      } catch {
        // A responsive candidate can change while decoding.
        if (!image.complete) return;
      }
    }

    preview.dataset.imageState = image.naturalWidth ? 'loaded' : 'failed';
  };

  const revealCached = () => document.querySelectorAll('.image-preview > img').forEach(reveal);
  document.addEventListener('load', (event) => reveal(event.target), true);
  document.addEventListener('error', (event) => reveal(event.target), true);
  document.addEventListener('DOMContentLoaded', revealCached);
  document.addEventListener('turbo:load', revealCached);
  document.documentElement.classList.add('image-previews-enabled');
})();
