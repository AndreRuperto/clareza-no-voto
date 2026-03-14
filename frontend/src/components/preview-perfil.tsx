import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

export function PreviewPerfil() {
  return (
    <section className="py-16 px-4 bg-gray-50">
      <div className="max-w-4xl mx-auto">
        <h2 className="text-3xl font-bold text-center mb-8">
          Perfil do Político
        </h2>
        <Card className="max-w-2xl mx-auto">
          <CardContent className="p-6">
            <div className="flex items-center gap-4 mb-6">
              <div className="w-16 h-16 rounded-full bg-blue-200 flex items-center justify-center text-2xl font-bold text-blue-800">
                MS
              </div>
              <div>
                <h3 className="text-xl font-bold">Maria Silva</h3>
                <div className="flex gap-2 mt-1">
                  <Badge variant="secondary">PT</Badge>
                  <Badge variant="outline">SP</Badge>
                  <Badge>Deputada</Badge>
                </div>
              </div>
            </div>
            <div className="grid grid-cols-3 gap-4 text-center">
              <div>
                <p className="text-2xl font-bold text-blue-600">87%</p>
                <p className="text-sm text-gray-500">Presença</p>
              </div>
              <div>
                <p className="text-2xl font-bold text-green-600">12</p>
                <p className="text-sm text-gray-500">Proposições</p>
              </div>
              <div>
                <p className="text-2xl font-bold text-red-600">R$ 45k</p>
                <p className="text-sm text-gray-500">Gastos/mês</p>
              </div>
            </div>
          </CardContent>
        </Card>
        <p className="text-center text-gray-500 mt-4">
          Crie sua conta para ver perfis completos com votações, gastos e
          promessas.
        </p>
      </div>
    </section>
  );
}
