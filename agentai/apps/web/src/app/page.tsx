import { internetMode } from "@/lib/server/access-config";
import { Dashboard } from "@/components/dashboard";
export default function HomePage() { return <Dashboard internet={internetMode()} />; }
