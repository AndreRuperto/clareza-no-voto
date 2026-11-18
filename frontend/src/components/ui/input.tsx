import * as React from "react"
import { Input as InputPrimitive } from "@base-ui/react/input"

import { cn } from "@/lib/utils"

function Input({ className, type, ...props }: React.ComponentProps<"input">) {
  return (
    <InputPrimitive
      type={type}
      data-slot="input"
      className={cn(
        "h-11 w-full min-w-0 rounded-lg border-[1.5px] border-input bg-folha px-3 text-[15px] text-tinta file:inline-flex file:h-6 file:border-0 file:bg-transparent file:text-sm file:font-medium file:text-tinta placeholder:text-tinta-2 hover:border-tinta disabled:cursor-not-allowed disabled:border-filete disabled:bg-grafite-claro aria-invalid:border-falha",
        className
      )}
      {...props}
    />
  )
}

export { Input }
