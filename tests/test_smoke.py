import pytest
from django.urls import reverse
from django.test import Client


@pytest.mark.django_db
def test_admin_site_is_up():
    client = Client()
    url = reverse("admin:index")
    response = client.get(url)
    assert response.status_code == 200
