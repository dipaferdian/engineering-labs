console.log(decodeURIComponent("hello+world"));

try {
  console.log(decodeURIComponent("%ZZ"));
} catch (error) {
  console.log(error.name);
}
