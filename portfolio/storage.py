"""Persistent media storage backed by Cloudinary."""

import uuid
from io import BytesIO
from pathlib import PurePosixPath
from urllib.request import urlopen

import cloudinary
import cloudinary.api
import cloudinary.uploader
import cloudinary.utils
from cloudinary.exceptions import NotFound
from django.core.exceptions import ImproperlyConfigured
from django.core.files.storage import Storage


class CloudinaryMediaStorage(Storage):
    """Store uploaded portfolio media in Cloudinary."""

    location_prefix = "cloudinary"
    raw_extensions = {".pdf", ".ico"}
    image_extensions = {
        ".jpg", ".jpeg", ".png", ".webp", ".gif",
        ".avif", ".bmp", ".tif", ".tiff", ".svg",
    }

    def __init__(self):
        super().__init__()

        config = cloudinary.config()

        if not config.cloud_name or not config.api_key or not config.api_secret:
            raise ImproperlyConfigured(
                "Cloudinary credentials are required for production media storage. "
                "Set CLOUDINARY_URL in the deployment environment."
            )

    def _parts(self, name):
        path = PurePosixPath(str(name))

        if (
            path.is_absolute()
            or ".." in path.parts
            or len(path.parts) < 3
            or path.parts[0] != self.location_prefix
            or path.parts[1] not in {"image", "raw"}
        ):
            raise ValueError("Invalid Cloudinary media storage name.")

        resource_type = path.parts[1]
        relative_path = "/".join(path.parts[2:])
        extension = PurePosixPath(relative_path).suffix.lower()

        if resource_type == "image":
            public_id = relative_path[:-len(extension)] if extension else relative_path
        else:
            public_id = relative_path

        return resource_type, public_id, extension

    def _save(self, name, content):
        original = PurePosixPath(str(name))

        if ".." in original.parts or original.is_absolute():
            raise ValueError("Invalid media upload path.")

        extension = original.suffix.lower()
        resource_type = (
            "raw" if extension in self.raw_extensions
            else "image" if extension in self.image_extensions
            else None
        )

        if resource_type is None:
            raise ValueError(
                f"Unsupported media file extension: {extension or '(none)'}"
            )

        folder = str(original.parent)
        if folder == ".":
            folder = "uploads"

        unique_id = uuid.uuid4().hex
        public_id = f"{folder}/{unique_id}"

        if resource_type == "raw":
            public_id += extension

        if hasattr(content, "seek"):
            content.seek(0)

        result = cloudinary.uploader.upload(
            content,
            public_id=public_id,
            resource_type=resource_type,
            type="upload",
            overwrite=False,
            unique_filename=False,
            use_filename=False,
        )

        stored_public_id = result.get("public_id", public_id)
        stored_format = (result.get("format") or extension.lstrip(".")).lower()

        if resource_type == "image":
            stored_name = (
                f"{self.location_prefix}/image/"
                f"{stored_public_id}.{stored_format}"
            )
        else:
            stored_name = (
                f"{self.location_prefix}/raw/{stored_public_id}"
            )

        return stored_name

    def get_available_name(self, name, max_length=None):
        # _save creates a UUID-based Cloudinary public ID, so the incoming
        # filename does not need a remote existence check.
        return name

    def exists(self, name):
        try:
            resource_type, public_id, _ = self._parts(name)
            cloudinary.api.resource(
                public_id,
                resource_type=resource_type,
                type="upload",
            )
            return True
        except NotFound:
            return False

    def url(self, name):
        resource_type, public_id, extension = self._parts(name)

        options = {
            "resource_type": resource_type,
            "secure": True,
        }

        if resource_type == "image" and extension:
            options["format"] = extension.lstrip(".")

        url, _ = cloudinary.utils.cloudinary_url(public_id, **options)
        return url

    def size(self, name):
        resource_type, public_id, _ = self._parts(name)
        result = cloudinary.api.resource(
            public_id,
            resource_type=resource_type,
            type="upload",
        )
        return int(result.get("bytes", 0))

    def _open(self, name, mode="rb"):
        if mode not in ("rb", "r"):
            raise ValueError("Cloudinary media files are read-only.")

        with urlopen(self.url(name), timeout=30) as response:
            content = response.read()

        return BytesIO(content)

    def delete(self, name):
        try:
            resource_type, public_id, _ = self._parts(name)
        except ValueError:
            return

        cloudinary.uploader.destroy(
            public_id,
            resource_type=resource_type,
            type="upload",
            invalidate=True,
        )
