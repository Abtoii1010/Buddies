# ```python
import base64
import re
import time
import uuid

import cloudinary
import cloudinary.uploader
import cloudinary.utils
import requests

from PIL import Image, UnidentifiedImageError

from django.conf import settings


MAX_IMAGE_SIZE = 5 * 1024 * 1024
MAX_IMAGE_DIMENSION = 6000

ALLOWED_FORMATS = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
}

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

CLOUDINARY_HOST = "api.cloudinary.com"

def validate_image(uploaded_file):
    """Validate an uploaded image using its actual contents."""

    if not uploaded_file:
        raise ValueError("Please select an image.")

    if uploaded_file.size > MAX_IMAGE_SIZE:
        raise ValueError("Images must be 5 MB or smaller.")

    try:
        uploaded_file.seek(0)

        with Image.open(uploaded_file) as image:
            image.verify()

        uploaded_file.seek(0)

        with Image.open(uploaded_file) as image:
            image_format = image.format

            if image_format not in ALLOWED_FORMATS:
                raise ValueError(
                    "Only JPEG, PNG and WebP images are supported."
                )

            if (
                image.width > MAX_IMAGE_DIMENSION
                or image.height > MAX_IMAGE_DIMENSION
            ):
                raise ValueError("Image dimensions are too large.")

            image.load()

        return ALLOWED_FORMATS[image_format][0]

    except ValueError:
        raise

    except (
        UnidentifiedImageError,
        OSError,
        SyntaxError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        raise ValueError("The selected file is not a valid or safe image.")

    finally:
        uploaded_file.seek(0)


def upload_chat_image(uploaded_file, user_id, conversation_id):
    """Upload an image as a private authenticated Cloudinary asset."""

    if not all(
        (
            settings.CLOUDINARY_CLOUD_NAME,
            settings.CLOUDINARY_API_KEY,
            settings.CLOUDINARY_API_SECRET,
        )
    ):
        raise RuntimeError("Cloudinary is not configured correctly.")

    image_format = validate_image(uploaded_file)

    public_id = (
        f"user_{user_id}/conversation_{conversation_id}/"
        f"{uuid.uuid4().hex}"
    )

    uploaded_file.seek(0)

    result = cloudinary.uploader.upload(
        uploaded_file,
        resource_type="image",
        type="authenticated",
        folder=settings.CLOUDINARY_IMAGE_FOLDER,
        public_id=public_id,
        overwrite=False,
        unique_filename=False,
        format=image_format,
    )

    return {
        "public_id": result["public_id"],
        "format": result.get("format", image_format),
    }


def get_secure_image_url(public_id, image_format):
    """Generate a temporary URL for displaying a private image."""

    if not public_id or not image_format:
        return None

    image_format = image_format.lower()

    if image_format not in ALLOWED_EXTENSIONS:
        return None

    return cloudinary.utils.private_download_url(
        public_id,
        image_format,
        resource_type="image",
        type="authenticated",
        expires_at=int(time.time()) + 3600,
        attachment=False,
    )


def get_chat_image_base64(public_id, image_format):
    """
    Retrieve a private Cloudinary image server-side and return:
    (base64_image_data, media_type)

    The image is never made publicly accessible by this function.
    """

    if not public_id or not image_format:
        raise ValueError("Image information is missing.")

    image_format = image_format.lower()

    if image_format not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported image format.")

    # Only accept IDs matching the structure created by this service.
    if (
        not re.fullmatch(r"[A-Za-z0-9_/-]+", public_id)
        or ".." in public_id
    ):
        raise ValueError("Invalid image reference.")

    image_url = get_secure_image_url(public_id, image_format)

    if not image_url:
        raise RuntimeError("Could not create a secure image URL.")

    # Only allow requests to Cloudinary's expected delivery host.
    from urllib.parse import urlparse

    parsed_url = urlparse(image_url)

    if (
        parsed_url.scheme != "https"
        or parsed_url.hostname != CLOUDINARY_HOST
    ):
        raise RuntimeError("Unexpected image storage destination.")

    image_bytes = bytearray()

    try:
        with requests.get(
            image_url,
            stream=True,
            timeout=(5, 20),
            allow_redirects=False,
        ) as response:

            response.raise_for_status()

            content_length = response.headers.get("Content-Length")

            if content_length and int(content_length) > MAX_IMAGE_SIZE:
                raise ValueError("Stored image exceeds the allowed size.")

            for chunk in response.iter_content(chunk_size=64 * 1024):
                if not chunk:
                    continue

                image_bytes.extend(chunk)

                if len(image_bytes) > MAX_IMAGE_SIZE:
                    raise ValueError("Stored image exceeds the allowed size.")

    except requests.RequestException as exc:
        raise RuntimeError("Could not retrieve the stored image.") from exc

    # Verify the downloaded bytes again before sending them to Claude.
    import io

    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            actual_format = image.format

            if actual_format not in ALLOWED_FORMATS:
                raise ValueError("Stored image has an unsupported format.")

            if (
                image.width > MAX_IMAGE_DIMENSION
                or image.height > MAX_IMAGE_DIMENSION
            ):
                raise ValueError("Stored image dimensions are too large.")

            image.verify()

    except (
        UnidentifiedImageError,
        OSError,
        SyntaxError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise ValueError("Stored image is invalid.") from exc

    expected_format = {
        "jpg": "JPEG",
        "jpeg": "JPEG",
        "png": "PNG",
        "webp": "WEBP",
    }[image_format]

    if actual_format != expected_format:
        raise ValueError("Stored image format does not match its record.")

    media_type = ALLOWED_FORMATS[actual_format][1]

    encoded_image = base64.standard_b64encode(
        bytes(image_bytes)
    ).decode("utf-8")

    return encoded_image, media_type


def delete_chat_image(public_id):
    """Delete a private authenticated Cloudinary image."""

    if not public_id:
        return

    cloudinary.uploader.destroy(
        public_id,
        resource_type="image",
        type="authenticated",
        invalidate=True,
    )
# ```