export const kes = (n) =>
  new Intl.NumberFormat("en-KE", { style: "currency", currency: "KES", minimumFractionDigits: 2 })
    .format(Number(n || 0));

export const num = (n) => new Intl.NumberFormat("en-KE").format(Number(n || 0));

export const titleCase = (s = "") => s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
