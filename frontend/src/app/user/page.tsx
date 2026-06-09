import { DashboardGuard } from "@/components/DashboardGuard";
import { ContractForm } from "@/components/ContractForm";

export default function UserPage() {
  return (
    <DashboardGuard
      role="user"
      title="Generate Contract"
      subtitle="Create a request and keep the workflow on the same job through admin approval."
    >
      <ContractForm />
    </DashboardGuard>
  );
}
