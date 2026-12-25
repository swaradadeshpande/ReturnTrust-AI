/**
 * Allowed values for the categorical return-form fields. These are the values
 * present in the training dataset (backend/data) — the model one-hot encodes
 * them, so offering anything else would silently score as "unknown".
 */
export const CITY_TIERS = ["Tier-1", "Tier-2", "Tier-3"];
export const PAYMENT_MODES = ["COD", "UPI", "Credit Card", "Debit Card", "NetBanking"];
export const PRODUCT_CATEGORIES = ["Apparel", "Beauty", "Electronics", "Footwear", "Home", "Jewelry"];
export const RETURN_REASONS = ["Changed Mind", "Defective Product", "Didn't Fit", "Not as Described", "Size Issue", "Wrong Item Received"];
export const CITIES = [
  "Bangalore", "Bhopal", "Bilaspur", "Chennai", "Coimbatore", "Delhi", "Hyderabad", "Indore", "Jaipur", "Jhansi",
  "Karimnagar", "Kolkata", "Lucknow", "Mumbai", "Nagpur", "Pune", "Rajahmundry", "Ratlam", "Rewa", "Sagar", "Surat",
];
