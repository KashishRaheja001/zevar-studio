from __future__ import annotations

from abc import ABC, abstractmethod


class ProviderError(RuntimeError):
    """A provider call failed. `retryable` tells the engine whether trying again may help."""

    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class ImageProvider(ABC):
    name: str = "base"
    deterministic: bool = False  # True: same input always gives the same output, so extra candidates are pointless
    checks_itself: bool = False  # True: output is built from the customer's own pixels, so the AI match check is not needed
    uses_roi_crop: bool = False  # True: generative AI benefits from a tight foreground crop around the piece
    uses_full_detail: bool = False  # True: the output is made of the photo's own pixels, so send the largest copy

    def supports(self, style_key: str) -> bool:
        """Can this provider make this look? The engine skips providers that cannot."""
        return True

    def render(self, image_jpeg: bytes, prompt: str, aspect_ratio: str, *, style: str, jewellery_type: str,
               seed: int | None = None, extra_images: list[bytes] | None = None) -> bytes:
        """Engine entry point. Generative providers only need `edit` (they read the prompt); others override this."""
        return self.edit(image_jpeg, prompt, aspect_ratio, seed=seed, extra_images=extra_images)

    @abstractmethod
    def available(self) -> bool:
        """True when credentials/config for this provider exist."""

    @abstractmethod
    def edit(self, image_jpeg: bytes, prompt: str, aspect_ratio: str, *, seed: int | None = None,
             extra_images: list[bytes] | None = None) -> bytes:
        """Return the generated image as PNG/JPEG/WEBP bytes."""
