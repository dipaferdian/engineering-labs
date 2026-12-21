const a = "\u00E9";
const b = "e\u0301";

console.log(a);
console.log(b);

console.log(a === b);

console.log(Buffer.from(a).toString("hex"));
console.log(Buffer.from(b).toString("hex"));

console.log(a.normalize("NFC") === b.normalize("NFC"));
