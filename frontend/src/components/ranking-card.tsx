import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface RankingCardProps {
  title: string;
  value: string;
  subtitle: string;
  color?: string;
}

export function RankingCard({ title, value, subtitle, color = "text-blue-600" }: RankingCardProps) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm text-gray-500">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <p className={`text-2xl font-bold ${color}`}>{value}</p>
        <p className="text-sm text-gray-500">{subtitle}</p>
      </CardContent>
    </Card>
  );
}
