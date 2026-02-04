document.getElementById("loginForm").addEventListener("submit", function(e) {
    e.preventDefault();

    fetch("/login", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
            email: document.getElementById("email").value,
            password: document.getElementById("password").value
        })
    })
    .then(res => res.json())
    .then(data => {
        document.getElementById("loginMessage").innerText = data.message;
    });
});
