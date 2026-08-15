import { useEffect, type RefObject } from "react";

/**
 * Feeds a video URL into a <video> element, transparently handling HLS (.m3u8)
 * manifests — which Cloudflare Stream and the Cloudflare R2 transcode pipeline both
 * serve — alongside plain progressive URLs (YouTube's native branch never reaches
 * this hook; MP4 URLs from the 'other'/'bunny'/'mux' providers pass through untouched).
 *
 * Safari plays .m3u8 natively via the plain `src` attribute; every other browser
 * needs hls.js, loaded lazily so non-HLS playback never pays for the bundle.
 */
export function useHlsSource(
  videoRef: RefObject<HTMLVideoElement | null>,
  src: string | null | undefined
) {
  useEffect(() => {
    const video = videoRef.current;
    if (!video || !src) return;

    const isHls = src.includes(".m3u8");

    if (!isHls) {
      video.src = src;
      return () => {
        video.removeAttribute("src");
        video.load();
      };
    }

    const supportsNativeHls = video.canPlayType("application/vnd.apple.mpegurl") !== "";
    if (supportsNativeHls) {
      video.src = src;
      return () => {
        video.removeAttribute("src");
        video.load();
      };
    }

    let cancelled = false;
    let hls: import("hls.js").default | null = null;

    import("hls.js").then(({ default: Hls }) => {
      if (cancelled) return;
      const currentVideo = videoRef.current;
      if (!currentVideo) return;

      if (!Hls.isSupported()) {
        currentVideo.src = src;
        return;
      }

      hls = new Hls();
      hls.loadSource(src);
      hls.attachMedia(currentVideo);
    });

    return () => {
      cancelled = true;
      hls?.destroy();
      hls = null;
    };
  }, [videoRef, src]);
}
