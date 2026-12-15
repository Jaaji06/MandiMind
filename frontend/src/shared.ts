export const money = (n?: number) =>
  n == null
    ? "—"
    : n.toLocaleString("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2,
      });
