import { Search, BarChart3, Bell } from "lucide-react";

const steps = [
  {
    num: 1,
    title: "Busque",
    desc: "Encontre qualquer deputado ou senador pelo nome, partido ou estado.",
    icon: Search,
  },
  {
    num: 2,
    title: "Analise",
    desc: "Rankings, gastos, presenca e etica — tudo com dados oficiais atualizados.",
    icon: BarChart3,
  },
  {
    num: 3,
    title: "Acompanhe",
    desc: "Siga politicos e receba atualizacoes sobre votacoes, gastos e presenca.",
    icon: Bell,
  },
];

export function ComoFunciona() {
  return (
    <section className="py-20 px-4">
      <div className="max-w-5xl mx-auto">
        {/* Section title */}
        <div className="text-center mb-16">
          <h2 className="text-3xl font-bold text-civic-blue">Como funciona</h2>
          <div className="w-12 h-1 bg-civic-amber rounded-full mx-auto mt-3" />
        </div>

        {/* Timeline */}
        <div className="relative">
          {/* Connecting line — horizontal on desktop, vertical on mobile */}
          <div className="hidden md:block absolute top-10 left-[calc(16.67%+20px)] right-[calc(16.67%+20px)] h-0.5 bg-civic-warm-100" />
          <div className="md:hidden absolute top-0 bottom-0 left-6 w-0.5 bg-civic-warm-100" />

          <div className="grid grid-cols-1 md:grid-cols-3 gap-12 md:gap-8">
            {steps.map((step, i) => (
              <div
                key={step.num}
                className="animate-fade-in relative flex md:flex-col items-start md:items-center gap-5 md:gap-0 pl-14 md:pl-0"
                style={{ animationDelay: `${0.1 + i * 0.15}s` }}
              >
                {/* Step number circle */}
                <div className="absolute left-0 md:relative md:left-auto w-12 h-12 md:w-14 md:h-14 rounded-full bg-civic-blue text-white flex items-center justify-center font-bold text-lg shadow-md z-10">
                  {step.num}
                </div>

                {/* Content */}
                <div className="md:mt-6 md:text-center">
                  {/* Icon */}
                  <div className="w-10 h-10 rounded-lg bg-civic-blue-muted flex items-center justify-center mb-3 md:mx-auto">
                    <step.icon className="w-5 h-5 text-civic-blue" />
                  </div>
                  <h3 className="text-lg font-bold text-foreground mb-1">
                    {step.title}
                  </h3>
                  <p className="text-sm text-muted-foreground leading-relaxed max-w-xs md:mx-auto">
                    {step.desc}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
