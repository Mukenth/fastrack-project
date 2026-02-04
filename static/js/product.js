fetch(`/api/product/${productId}`)
  .then(res => res.json())
  .then(product => {
    document.getElementById("name").innerText = product.product_name;
    document.getElementById("price").innerText = "₹" + product.price;
    document.getElementById("description").innerText = product.description;
    document.getElementById("mainImage").src = "/static/image/" + product.image_path;

    document.getElementById("addToCartBtn").onclick = () => {
      let cart = JSON.parse(localStorage.getItem("cart")) || [];
      let item = cart.find(i => i.id == productId);
      if (item) item.qty += 1;
      else cart.push({
        id: productId,
        name: product.product_name,
        price: product.price,
        image: product.image_path,
        qty: 1
      });
      localStorage.setItem("cart", JSON.stringify(cart));
      alert("Added to cart");
    };
  })
  .catch(err => console.error(err));
