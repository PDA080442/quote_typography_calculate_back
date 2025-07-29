import pytest
from stagirovka.models import MyModel


@pytest.mark.django_db
def test_my_model_str():
    m = MyModel.objects.create(name="Hello")
    assert str(m) == "Hello"
