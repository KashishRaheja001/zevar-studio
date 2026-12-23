// Phone photos are far larger than the pipeline uses (the server keeps at most 2048 px on the long side), so most of
// each upload was thrown away on arrival. Shrink big ones in the browser first. The cap stays above 2048 so that the
// server still does the final, higher-quality resize and fine stone detail is not lost to the browser's scaler.
const MAX_SIDE = 2560;
const MIN_SIDE = 400; // the server rejects photos with a shorter side than this

export async function shrinkForUpload(file: File): Promise<File> {
  try {
    const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
    const scale = MAX_SIDE / Math.max(bitmap.width, bitmap.height);
    const width = Math.round(bitmap.width * scale);
    const height = Math.round(bitmap.height * scale);
    if (scale >= 1 || Math.min(width, height) < MIN_SIDE) { bitmap.close(); return file; }

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) { bitmap.close(); return file; }
    ctx.fillStyle = "#fff"; // transparent areas become white, as the server would do
    ctx.fillRect(0, 0, width, height);
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(bitmap, 0, 0, width, height);
    bitmap.close();

    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.95));
    if (!blob || blob.size >= file.size) return file;
    return new File([blob], file.name.replace(/\.[^.]+$/, "") + ".jpg", { type: "image/jpeg" });
  } catch {
    return file; // formats the browser cannot decode (often HEIC) go up unchanged
  }
}
