import { Link } from "react-router-dom";
import { Compass } from "lucide-react";
import { EmptyState } from "@/components/ui/States";
import { Button } from "@/components/ui/Button";
export default function NotFoundPage() {
  return <EmptyState icon={Compass} title="Page not found" message="That address doesn't exist." action={<Link to="/"><Button>Back to dashboard</Button></Link>} />;
}
