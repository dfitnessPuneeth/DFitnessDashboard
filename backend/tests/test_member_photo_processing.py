from io import BytesIO

import pytest
from PIL import Image

from app.services.member_photo_service import (
    MAX_MEMBER_PHOTO_OUTPUT_BYTES,
    MAX_MEMBER_PHOTO_UPLOAD_BYTES,
    MemberPhotoValidationError,
    normalise_member_photo,
)


def make_image(image_format: str = "JPEG", size: tuple[int, int] = (1600, 900)) -> bytes:
    image = Image.new("RGB", size, color=(120, 80, 40))
    output = BytesIO()
    image.save(output, format=image_format)
    return output.getvalue()


def test_normalise_jpeg_returns_square_webp_below_size_limit():
    result = normalise_member_photo(make_image())
    assert 0 < len(result) <= MAX_MEMBER_PHOTO_OUTPUT_BYTES
    with Image.open(BytesIO(result)) as image:
        assert image.format == "WEBP"
        assert image.size == (512, 512)


def test_normalise_png_returns_webp():
    result = normalise_member_photo(make_image("PNG", (300, 500)))
    with Image.open(BytesIO(result)) as image:
        assert image.format == "WEBP"
        assert image.size == (512, 512)


def test_rejects_empty_and_non_image_payloads():
    with pytest.raises(MemberPhotoValidationError, match="Choose an image"):
        normalise_member_photo(b"")
    with pytest.raises(MemberPhotoValidationError, match="valid supported image"):
        normalise_member_photo(b"this is not an image")


def test_rejects_unsupported_image_format():
    gif = BytesIO()
    Image.new("RGB", (10, 10)).save(gif, format="GIF")
    with pytest.raises(MemberPhotoValidationError, match="JPEG, PNG or WebP"):
        normalise_member_photo(gif.getvalue())


def test_rejects_original_larger_than_five_megabytes():
    with pytest.raises(MemberPhotoValidationError, match="5 MB or smaller"):
        normalise_member_photo(b"x" * (MAX_MEMBER_PHOTO_UPLOAD_BYTES + 1))
