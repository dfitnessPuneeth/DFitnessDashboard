from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_MEMBER_PHOTO_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_MEMBER_PHOTO_OUTPUT_BYTES = 200 * 1024
MAX_MEMBER_PHOTO_DIMENSION = 512
MAX_MEMBER_PHOTO_PIXELS = 25_000_000


class MemberPhotoValidationError(ValueError):
    pass


def normalise_member_photo(raw: bytes) -> bytes:
    """Decode, orient, square-crop and re-encode an image as a small metadata-free WebP."""
    if not raw:
        raise MemberPhotoValidationError("Choose an image before uploading")
    if len(raw) > MAX_MEMBER_PHOTO_UPLOAD_BYTES:
        raise MemberPhotoValidationError("The original image must be 5 MB or smaller")

    try:
        with Image.open(BytesIO(raw)) as source:
            if source.format not in {"JPEG", "PNG", "WEBP"}:
                raise MemberPhotoValidationError("Use a JPEG, PNG or WebP image")
            if source.width <= 0 or source.height <= 0:
                raise MemberPhotoValidationError("The image dimensions are invalid")
            if source.width * source.height > MAX_MEMBER_PHOTO_PIXELS:
                raise MemberPhotoValidationError("The image dimensions are too large")
            source.load()
            oriented = ImageOps.exif_transpose(source)
            if oriented.mode in {"RGBA", "LA"} or "transparency" in oriented.info:
                rgba = oriented.convert("RGBA")
                background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                background.alpha_composite(rgba)
                prepared = background.convert("RGB")
            else:
                prepared = oriented.convert("RGB")
            square = ImageOps.fit(
                prepared,
                (MAX_MEMBER_PHOTO_DIMENSION, MAX_MEMBER_PHOTO_DIMENSION),
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.42),
            )
    except MemberPhotoValidationError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError) as exc:
        raise MemberPhotoValidationError("The selected file is not a valid supported image") from exc

    # Most profile photos finish well below 100 KB. Reduce quality and then size
    # further for high-detail images so the stored object has a firm size ceiling.
    for dimension in (512, 448, 384, 320, 256):
        candidate = square if square.size == (dimension, dimension) else square.resize(
            (dimension, dimension), Image.Resampling.LANCZOS
        )
        for quality in (82, 76, 70, 64, 58, 52, 46):
            output = BytesIO()
            candidate.save(output, format="WEBP", quality=quality, method=6)
            encoded = output.getvalue()
            if len(encoded) <= MAX_MEMBER_PHOTO_OUTPUT_BYTES:
                return encoded

    raise MemberPhotoValidationError(
        "This image could not be compressed below 200 KB. Please choose another photo."
    )
