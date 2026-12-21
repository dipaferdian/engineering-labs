const url = new URL(
  "/products?id=&category=computer&debug",
  "http://localhost",
);

console.log(url.searchParams.get("id"));
console.log(url.searchParams.get("category"));
console.log(url.searchParams.get("debug"));
console.log(url.searchParams.get("limit"));

console.log(url.searchParams.has("id"));
console.log(url.searchParams.has("limit"));

const url2 = new URL("/files/a%2Fb", "http://localhost");

console.log(url2.pathname);

const params = new URLSearchParams("q=%ZZ");

console.log(params.get("q"));
