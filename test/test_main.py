def test_product(authorized_client, session, products, product_1, product_2):
    session.add_all(products)
    session.commit()
    response = authorized_client.get("/products?limit=2")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2

    assert data[0]["productname"] == product_1["productname"]
    assert data[0]["price"] == product_1["price"]

    assert data[1]["productname"] == product_2["productname"]
    assert data[1]["price"] == product_2["price"]


def test_products_un_autorized(client, session, products):
    session.add_all(products)
    session.commit()
    response = client.get("/products?limit=2")
    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


def test_add_product(authorized_super_client, product_1):
    response = authorized_super_client.post("/products", json=product_1)
    assert response.status_code == 200
    data = response.json()

    assert data["productname"] == product_1["productname"]
    assert data["price"] == product_1["price"]


def test_add_product_not_menedger(authorized_client, product_1):
    response = authorized_client.post("/products", json=product_1)
    assert response.status_code == 403
    assert response.json() == {"detail": "Permission denied"}


def test_add_product_an_autorized(client, product_1):
    response = client.post("/products", json=product_1)
    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


def test_delete_product(authorized_super_client, session, products, product_1):
    session.add_all(products)
    session.commit()

    response = authorized_super_client.delete(f"/products/{product_1["productname"]}")

    assert response.status_code == 200
    assert response.json() == {"Product delete": True}


def test_delete_product_not_menedger(authorized_client, session, products):
    session.add_all(products)
    session.commit()

    response = authorized_client.delete("/products/1")

    assert response.status_code == 403
    assert response.json() == {"detail": "Permission denied"}


def test_delete_product_an_autorized(client, session, products):
    session.add_all(products)
    session.commit()

    response = client.delete("/products/1")

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


def test_bad_delete_product(authorized_super_client, session, products):
    session.add_all(products)
    session.commit()

    response = authorized_super_client.delete("/products/4")

    assert response.status_code == 404
    assert response.json() == {"detail": "Product not found"}


def test_path_product(authorized_super_client, session, products, product_1, product_2):
    session.add_all(products)
    session.commit()

    response = authorized_super_client.patch(
        f"/products/{product_1["productname"]}", json=product_2
    )

    assert response.status_code == 200
    data = response.json()

    assert data["productname"] == product_2["productname"]
    assert data["price"] == product_2["price"]


def test_path_product_not_menedger(
    authorized_client, session, products, product_1, product_2
):
    session.add_all(products)
    session.commit()

    response = authorized_client.patch(
        f"/products/{product_1["productname"]}", json=product_2
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "Permission denied"}


def test_path_product_an_autorized(client, session, products, product_2):
    session.add_all(products)
    session.commit()

    response = client.patch("/products/1", json=product_2)

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


def test_bad_path_product(authorized_super_client, session, products, product_2):
    session.add_all(products)
    session.commit()

    response = authorized_super_client.patch("/products/4", json=product_2)

    assert response.status_code == 404
    assert response.json() == {"detail": "Product not found"}


def test_product_order(authorized_client, test_user, session, products, new_order):
    user, password = test_user
    session.add_all(products)
    session.commit()

    response = authorized_client.post("/products/order", json=new_order)

    assert response.status_code == 200
    data = response.json()

    assert data["order"] == new_order["order"]
    assert data["quantity"] == new_order["quantity"]
    assert data["username"] == user.username


def test_product_order_alredy(authorized_client, test_user, session, orders, new_order):
    session.add_all(orders)
    session.commit()

    response = authorized_client.post("/products/order", json=new_order)

    assert response.status_code == 200
    assert response.json() == {"You order add": new_order["quantity"]}


def test_my_orders(authorized_client, session, orders):
    session.add_all(orders)
    session.commit()

    response = authorized_client.get("/my_orders")

    assert response.status_code == 200
    data = response.json()

    total_sum = sum(order.product.price * order.quantity for order in orders)

    assert data["Total cost"] == total_sum
