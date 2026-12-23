// Phone photos can be larger than anything we deliver, so shrink the very big ones in the browser first. The cap is the
// server's own (DETAIL_SIDE in preprocess.py): the piece is cut from these pixels, so shrinking further loses stone detail.
const MAX_SIDE = 4096;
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
