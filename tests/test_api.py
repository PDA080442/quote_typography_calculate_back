import pytest
from rest_framework.test import APIClient
from django.urls import reverse


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_list_endpoint(api_client):
    url = reverse("mymodel-list")
    response = api_client.get(url)
    assert response.status_code == 200
    assert isinstance(response.json(), list)
