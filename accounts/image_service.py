import uuid
from io import BytesIO

import cloudinary
import cloudinary.uploader
import cloudinary.utils

from PIL import Image, UnidentifiedImageError

from django.conf import settings


MAX_IMAGE_SIZE = 5 * 1024 * 1024

ALLOWED_FORMATS = {
    "JPEG": "jpg",
    "PNG": "png",
    "WEBP": "webp",
}


def validate_image(uploaded_file):
    """
    Validate an uploaded image using its actual contents,
    rather than trusting its filename or MIME type.
    """

    if not uploaded_file:
        raise ValueError("Please select an image.")

    if uploaded_file.size > MAX_IMAGE_SIZE:
        raise ValueError("Images must be 5 MB or smaller.")

    try:
        uploaded_file.seek(0)

        image = Image.open(uploaded_file)

        image.verify()

        uploaded_file.seek(0)

        image = Image.open(uploaded_file)

        image_format = image.format

        if image_format not in ALLOWED_FORMATS:
            raise ValueError(
                "Only JPEG, PNG and WebP images are supported."
            )

        if image.width > 6000 or image.height > 6000:
            raise ValueError("Image dimensions are too large.")

        uploaded_file.seek(0)

        return ALLOWED_FORMATS[image_format]

    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ValueError("The selected file is not a valid image.")

    finally:
        uploaded_file.seek(0)


def upload_chat_image(uploaded_file, user_id, conversation_id):
    """
    Upload an image as an authenticated Cloudinary asset.
    """

    if not (
        settings.CLOUDINARY_CLOUD_NAME
        and settings.CLOUDINARY_API_KEY
        and settings.CLOUDINARY_API_SECRET
    ):
        raise RuntimeError(
            "Cloudinary is not configured correctly."
        )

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
    """
    Generate a time-limited signed URL for an authenticated image.
    """

    import time

    if not public_id or not image_format:
        return None

    return cloudinary.utils.private_download_url(
        public_id,
        image_format,
        resource_type="image",
        type="authenticated",
        expires_at=int(time.time()) + 3600,
        attachment=False,
    )
    
def delete_chat_image(public_id):
    """
    Delete an authenticated image from Cloudinary.
    """

    if not public_id:
        return

    cloudinary.uploader.destroy(
        public_id,
        resource_type="image",
        type="authenticated",
        invalidate=True,
    )