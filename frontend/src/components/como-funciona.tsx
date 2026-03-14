import { Search, BarChart3, Bell } from "lucide-react";

export function ComoFunciona() {
  const steps = [
    {
      title: "1. Pesquise",
      desc: "Encontre qualquer deputado ou senador pelo nome.",
      icon: Search,
    },
    {
      title: "2. Compare",
      desc: "Rankings e indicadores mostram quem realmente trabalha.",
      icon: BarChart3,
    },
    {
      title: "3. Acompanhe",
      desc: "Siga políticos e receba atualizações sobre votações, gastos e presença.",
      icon: Bell,
    },
  ];

  return (
    <section className="py-16 px-4">
      <div className="max-w-4xl mx-auto text-center">
        <h2 className="text-3xl font-bold mb-12">Como Funciona</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {steps.map((step) => (
            <div key={step.title} className="flex flex-col items-center">
              <div className="w-16 h-16 rounded-full bg-blue-100 flex items-center justify-center mb-4">
                <step.icon className="w-8 h-8 text-blue-700" />
              </div>
              <h3 className="text-xl font-semibold mb-2">{step.title}</h3>
              <p className="text-gray-600">{step.desc}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
