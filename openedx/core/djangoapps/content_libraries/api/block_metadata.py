"""
Content libraries data classes related to XBlocks/Components.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime

from django.utils.translation import gettext as _
from opaque_keys.edx.locator import LibraryUsageLocatorV2
from openedx.core.djangoapps.user_api.accounts.image_helpers import get_profile_image_urls_for_user
from .libraries import (
    library_component_usage_key,
    PublishableItem,
)

# The public API is only the following symbols:
__all__ = [
    "LibraryXBlockMetadata",
    "LibraryXBlockStaticFile",
    "LibraryComponentHistoryEntry",
    "LibraryComponentContributor",
    "LibraryComponentPublishHistoryGroup",
]


@dataclass(frozen=True, kw_only=True)
class LibraryXBlockMetadata(PublishableItem):
    """
    Class that represents the metadata about an XBlock in a content library.
    """
    usage_key: LibraryUsageLocatorV2

    @classmethod
    def from_component(cls, library_key, component, associated_collections=None):
        """
        Construct a LibraryXBlockMetadata from a Component object.
        """
        # Import content_tagging.api here to avoid circular imports
        from openedx.core.djangoapps.content_tagging.api import get_object_tag_counts
        last_publish_log = component.versioning.last_publish_log

        published_by = None
        if last_publish_log and last_publish_log.published_by:
            published_by = last_publish_log.published_by.username

        draft = component.versioning.draft
        published = component.versioning.published
        last_draft_created = draft.created if draft else None
        last_draft_created_by = draft.publishable_entity_version.created_by if draft else None
        usage_key = library_component_usage_key(library_key, component)
        tags = get_object_tag_counts(str(usage_key), count_implicit=True)

        return cls(
            usage_key=usage_key,
            display_name=draft.title,
            created=component.created,
            created_by=component.created_by.username if component.created_by else None,
            modified=draft.created,
            draft_version_num=draft.version_num,
            published_version_num=published.version_num if published else None,
            published_display_name=published.title if published else None,
            last_published=None if last_publish_log is None else last_publish_log.published_at,
            published_by=published_by,
            last_draft_created=last_draft_created,
            last_draft_created_by=last_draft_created_by,
            has_unpublished_changes=component.versioning.has_unpublished_changes,
            collections=associated_collections or [],
            tags_count=tags.get(str(usage_key), 0),
            can_stand_alone=component.publishable_entity.can_stand_alone,
        )


@dataclass(frozen=True)
class LibraryComponentHistoryEntry:
    """
    One entry in the history of a library component.
    """
    changed_by: LibraryComponentContributor | None
    changed_at: datetime
    title: str  # title at time of change
    block_type: str
    action: str  # "edited" | "renamed"


@dataclass(frozen=True)
class LibraryComponentContributor:
    """
    A contributor in a publish history group, with profile image URLs.
    """
    username: str
    profile_image_urls: dict  # {"full": str, "large": str, "medium": str, "small": str}

    @classmethod
    def from_user(cls, user, request=None) -> 'LibraryComponentContributor':
        return cls(
            username=user.username,
            profile_image_urls=get_profile_image_urls_for_user(user, request),
        )


@dataclass(frozen=True)
class LibraryComponentPublishHistoryGroup:
    """
    Summary of a publish event for a library component.

    Each instance represents one PublishLogRecord for the component, and
    includes the set of contributors who authored draft changes between the
    previous publish and this one.
    """
    publish_log_uuid: str
    published_by: object  # AUTH_USER_MODEL instance or None
    published_at: datetime
    title: str  # title at time of publish
    block_type: str
    contributors: list[LibraryComponentContributor]  # distinct authors of versions in this group
    contributors_count: int


@dataclass(frozen=True)
class LibraryXBlockStaticFile:
    """
    Class that represents a static file in a content library, associated with
    a particular XBlock.
    """
    # File path e.g. "diagram.png"
    # In some rare cases it might contain a folder part, e.g. "en/track1.srt"
    path: str
    # Publicly accessible URL where the file can be downloaded
    url: str
    # Size in bytes
    size: int
