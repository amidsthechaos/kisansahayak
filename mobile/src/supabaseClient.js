// mobile/src/supabaseClient.js
import { createClient } from "@supabase/supabase-js";

// Set these in your local environment or replace with values
const SUPABASE_URL = process.env.EXPO_PUBLIC_SUPABASE_URL || "https://YOUR-SUPABASE.supabase.co";
const SUPABASE_KEY = process.env.EXPO_PUBLIC_SUPABASE_KEY || "YOUR_ANON_OR_SERVICE_KEY";

export const supabase = createClient(SUPABASE_URL, SUPABASE_KEY);
