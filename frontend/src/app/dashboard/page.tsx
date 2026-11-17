import { redirect } from "next/navigation";

// Endereço antigo dos rankings: links salvos e o pós-login antigo continuam funcionando
export default function DashboardAntigo() {
  redirect("/rankings");
}
