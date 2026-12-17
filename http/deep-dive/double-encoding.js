const original = "hello world";

const encodedOnce = encodeURIComponent(original);

const encodedTwice = encodeURIComponent(encodedOnce);

const decodedOnce = decodeURIComponent(encodedTwice);

const decodedTwice = decodeURIComponent(decodedOnce);

console.log("Original      :", original);
console.log("Encoded once  :", encodedOnce);
console.log("Encoded twice :", encodedTwice);
console.log("Decoded once  :", decodedOnce);
console.log("Decoded twice :", decodedTwice);

const url = new URL("/search?q=hello%2520world", "http://localhost");

const value = url.searchParams.get("q");

console.log(value);
// hello%20world
