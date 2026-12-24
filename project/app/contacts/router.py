from fastapi import APIRouter, Depends, HTTPException, status
from fastapi import Response
from sqlalchemy.orm import Session

from app.applications.models import Application # &line[ContactLinks]
from app.applications.router import get_application_or_404 # &line[ContactLinks]
from app.contacts import service
from app.contacts.models import Contact
from app.contacts.schemas import ContactCreate # &line[AddContact]
from app.contacts.schemas import ContactDetailRead # &line[ListContactApplications]
from app.contacts.schemas import ContactRead
from app.contacts.schemas import ContactUpdate # &line[UpdateContact]
from app.database import get_db

router = APIRouter(prefix="/contacts", tags=["contacts"])
# &begin[ContactLinks]
links_router = APIRouter(prefix="/applications/{application_id}/contacts", tags=["contacts"])
# &end[ContactLinks]


def get_contact_or_404(contact_id: int, db: Session = Depends(get_db)) -> Contact:
    contact = service.get_contact(db, contact_id)
    if contact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")
    return contact


# &begin[AddContact]
@router.post("", response_model=ContactRead, status_code=status.HTTP_201_CREATED)
def add_contact(data: ContactCreate, db: Session = Depends(get_db)):
    return service.add_contact(db, data)
# &end[AddContact]


# &begin[ListContacts]
@router.get("", response_model=list[ContactRead])
def list_contacts(db: Session = Depends(get_db)):
    return service.list_contacts(db)
# &end[ListContacts]


# &begin[GetContact]
@router.get("/{contact_id}", response_model=ContactDetailRead) # &line[ListContactApplications]
def get_contact(contact: Contact = Depends(get_contact_or_404)):
    return contact
# &end[GetContact]


# &begin[UpdateContact]
@router.patch("/{contact_id}", response_model=ContactRead)
def update_contact(
    data: ContactUpdate,
    contact: Contact = Depends(get_contact_or_404),
    db: Session = Depends(get_db),
):
    return service.update_contact(db, contact, data)
# &end[UpdateContact]


# &begin[DeleteContact]
@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact: Contact = Depends(get_contact_or_404),
    db: Session = Depends(get_db),
):
    service.delete_contact(db, contact)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
# &end[DeleteContact]


# &begin[ContactLinks]
# &begin[LinkContact]
@links_router.put("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def link_contact(
    application: Application = Depends(get_application_or_404),
    contact: Contact = Depends(get_contact_or_404),
    db: Session = Depends(get_db),
):
    service.link_contact(db, application, contact)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
# &end[LinkContact]


# &begin[UnlinkContact]
@links_router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def unlink_contact(
    application: Application = Depends(get_application_or_404),
    contact: Contact = Depends(get_contact_or_404),
    db: Session = Depends(get_db),
):
    try:
        service.unlink_contact(db, application, contact)
    except service.ContactNotLinkedError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
# &end[UnlinkContact]


# &begin[ListApplicationContacts]
@links_router.get("", response_model=list[ContactRead])
def list_application_contacts(application: Application = Depends(get_application_or_404)):
    return service.list_application_contacts(application)
# &end[ListApplicationContacts]
# &end[ContactLinks]
