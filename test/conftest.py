import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine, pool

from app.database import get_session
from app.main import Order, Product, app
from app.register import SuperUser, hash_password

sqlite_url = "sqlite://"
test_engine = create_engine(
    sqlite_url, connect_args={"check_same_thread": False}, poolclass=pool.StaticPool
)


def get_test_session():
    with Session(test_engine) as session:
        yield session


@pytest.fixture(name="session")
def session_fixture():
    SQLModel.metadata.create_all(test_engine)

    with Session(test_engine) as session:
        yield session
    SQLModel.metadata.drop_all(test_engine)


@pytest.fixture(name="client")
def client_fixture(session):
    app.dependency_overrides[get_session] = get_test_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="test_superuser")
def test_super_user_fixture(session):
    password = "passwordtest"
    hashed_pw = hash_password(password)

    user = SuperUser(
        username="user_test",
        hashed_password=hashed_pw,
        menedger=True,
        superuser=True,
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    return user, password


@pytest.fixture(name="authorized_super_client")
def authorized_super_client_fixture(client, test_superuser):
    user, password = test_superuser

    response = client.post(
        "/login", data={"username": user.username, "password": password}
    )

    token = response.json()["access_token"]

    client.headers.update({"Authorization": f"Bearer {token}"})

    return client


@pytest.fixture(name="test_user")
def test_user_fixture(session):
    password = "passwordtest"
    hashed_pw = hash_password(password)

    user = SuperUser(
        username="user_test",
        hashed_password=hashed_pw,
        menedger=False,
        superuser=False,
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    return user, password


@pytest.fixture(name="authorized_client")
def authorized_client_fixture(client, test_user):
    user, password = test_user

    response = client.post(
        "/login", data={"username": user.username, "password": password}
    )

    token = response.json()["access_token"]

    client.headers.update({"Authorization": f"Bearer {token}"})

    return client


@pytest.fixture(name="product_1")
def product_1():
    return {"productname": "Product 1", "price": 100, "id": 1}


@pytest.fixture(name="product_2")
def product_2():
    return {"productname": "Product 2", "price": 200, "id": 2}


@pytest.fixture(name="product_3")
def product_3():
    return {"productname": "Product 3", "price": 300, "id": 3}


@pytest.fixture(name="products")
def products(product_1, product_2, product_3):
    return [Product(**product_1), Product(**product_2), Product(**product_3)]


@pytest.fixture(name="user")
def user():
    return {"username": "test", "password": "passwordtest"}


@pytest.fixture(name="new_order")
def new_order():
    return {"order": True, "productname": "Product 1", "quantity": 2}


@pytest.fixture(name="order_1")
def order_1(test_user, product_1):
    user_data, password = test_user
    user = user_data.username
    return {
        "order": True,
        "quantity": 1,
        "username": user,
        "product_id": product_1["id"],
    }


@pytest.fixture(name="order_2")
def order_2(test_user, product_2):
    user_data, password = test_user
    user = user_data.username
    return {
        "order": True,
        "quantity": 2,
        "username": user,
        "product_id": product_2["id"],
    }


@pytest.fixture(name="orders")
def orders(order_1, order_2, products, session):
    session.add_all(products)
    session.commit()
    return [Order(**order_1), Order(**order_2)]


@pytest.fixture(name="user_hash")
def user_hash():
    return {"username": "test", "hashed_password": hash_password("passwordtest")}
