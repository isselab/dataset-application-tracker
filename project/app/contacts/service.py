import unicodedata

from sqlalchemy import select # &line[ListContacts]
from sqlalchemy.orm import Session

from app.applications.models import Application # &line[ContactLinks]
from app.contacts.models import Contact
from app.contacts.schemas import ContactCreate # &line[AddContact]
from app.contacts.schemas import ContactUpdate # &line[UpdateContact]


# &begin[AddContact]
def add_contact(db: Session, data: ContactCreate) -> Contact:
    contact = Contact(**data.model_dump())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact
# &end[AddContact]


def _name_sort_key(contact: Contact) -> tuple[str, int]:
    """Ignore case and accents, so that e.g. "Özlem" sorts under O instead of after Z."""
    decomposed = unicodedata.normalize("NFKD", contact.name)
    base = "".join(c for c in decomposed if not unicodedata.combining(c))
    return base.casefold(), contact.id


# &begin[ListContacts]
def list_contacts(db: Session) -> list[Contact]:
    # Sorted here because SQLite only ignores case for ASCII letters.
    return sorted(db.scalars(select(Contact)), key=_name_sort_key)
# &end[ListContacts]


def get_contact(db: Session, contact_id: int) -> Contact | None:
    return db.get(Contact, contact_id)


# &begin[UpdateContact]
def update_contact(db: Session, contact: Contact, data: ContactUpdate) -> Contact:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(contact, field, value)
    db.commit()
    db.refresh(contact)
    return contact
# &end[UpdateContact]


# &begin[DeleteContact]
def delete_contact(db: Session, contact: Contact) -> None:
    db.delete(contact)
    db.commit()
# &end[DeleteContact]


# &begin[ContactLinks]
# &begin[LinkContact]
def link_contact(db: Session, application: Application, contact: Contact) -> None:
    """Link a contact to an application; does nothing if they are already linked."""
    if contact not in application.contacts:
        application.contacts.append(contact)
        db.commit()
# &end[LinkContact]


# &begin[UnlinkContact]
class ContactNotLinkedError(ValueError):
    """Raised when removing a link that doesn't exist."""


def unlink_contact(db: Session, application: Application, contact: Contact) -> None:
    if contact not in application.contacts:
        raise ContactNotLinkedError("Contact is not linked to this application")
    application.contacts.remove(contact)
    db.commit()
# &end[UnlinkContact]


# &begin[ListApplicationContacts]
def list_application_contacts(application: Application) -> list[Contact]:
    return sorted(application.contacts, key=_name_sort_key)
# &end[ListApplicationContacts]
# &end[ContactLinks]
