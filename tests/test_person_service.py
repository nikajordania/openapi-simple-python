from uuid import uuid4

import pytest
from assertpy import assert_that
from person_api_client import Person, PersonControllerApi
from person_api_client.exceptions import NotFoundException

from tests.logging_client import LoggingApiClient

person_service = PersonControllerApi(LoggingApiClient())


def test_create_and_get_author():
    persons = person_service.get_all_persons()

    assert_that(person_service.api_client.last_response.status).is_equal_to(200)
    assert_that(persons).is_instance_of(list)


def test_created_person_can_be_read_by_id():
    created = person_service.create_person(Person(name="Nino", lastname="Beridze", group_name="QA", age=30))
    try:
        person = person_service.get_person_by_id(created.id)

        assert_that(person_service.api_client.last_response.status).is_equal_to(200)
        assert_that(person).is_equal_to(Person(id=created.id, name="Nino", lastname="Beridze", group_name="QA", age=30))
    finally:
        person_service.delete_person(created.id)


def test_update_changes_person():
    created = person_service.create_person(Person(name="Nino", lastname="Beridze", group_name="QA", age=30))
    try:
        person_service.update_person(created.id, Person(name="Nino", lastname="Kapanadze", group_name="QA", age=31))

        person = person_service.get_person_by_id(created.id)
        assert_that(person.lastname).is_equal_to("Kapanadze")
        assert_that(person.age).is_equal_to(31)
    finally:
        person_service.delete_person(created.id)


def test_filter_by_group_and_age():
    group = f"QA-{uuid4()}"  # unique, so only this test's persons are in the group
    young = person_service.create_person(Person(name="Luka", lastname="Young", group_name=group, age=20))
    old = person_service.create_person(Person(name="Giorgi", lastname="Old", group_name=group, age=60))
    try:
        persons = person_service.get_all_persons_by_group_name_and_age_less_than(group, age=40)

        assert_that(persons).extracting("name").is_equal_to(["Luka"])
    finally:
        person_service.delete_person(young.id)
        person_service.delete_person(old.id)


def test_deleted_person_is_not_found():
    created = person_service.create_person(Person(name="Nino", lastname="Beridze", group_name="QA", age=30))

    person_service.delete_person(created.id)

    with pytest.raises(NotFoundException) as error:
        person_service.get_person_by_id(created.id)
    assert_that(error.value.status).is_equal_to(404)
