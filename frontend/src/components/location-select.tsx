"use client";

import { Select } from "@base-ui/react/select";
import Image from "next/image";
import { Check, ChevronDown, MapPin } from "lucide-react";

export interface LocationOption {
  value: string;
  label: string;
  description?: string;
  flag?: string;
}

interface LocationSelectProps {
  id: string;
  label: string;
  placeholder: string;
  value: string;
  options: LocationOption[];
  disabled?: boolean;
  onValueChange: (value: string) => void;
}

export function LocationSelect({
  id, label, placeholder, value, options, disabled, onValueChange,
}: LocationSelectProps) {
  const selected = options.find(option => option.value === value);

  return (
    <div className="min-w-0 space-y-2">
      <label id={`${id}-label`} htmlFor={id} className="block text-sm font-semibold text-tinta">
        {label}
      </label>
      <Select.Root
        value={value || null}
        onValueChange={next => onValueChange(next ?? "")}
        items={options}
        disabled={disabled}
      >
        <Select.Trigger
          id={id}
          aria-labelledby={`${id}-label`}
          title={selected?.label}
          className="flex h-14 w-full min-w-0 items-center gap-3 rounded-lg border-[1.5px] border-input bg-folha px-4 text-left text-[15px] text-tinta hover:border-tinta disabled:cursor-not-allowed disabled:border-filete disabled:bg-grafite-claro data-popup-open:border-tinta"
        >
          <Select.Value className="flex min-w-0 flex-1 items-center gap-3">
            {selected ? (
              <>
                {selected.flag && <Image src={selected.flag} alt="" aria-hidden="true" width={30} height={20} unoptimized className="h-5 w-[30px] shrink-0 rounded-sm object-cover ring-1 ring-tinta/10" />}
                <span className="min-w-0 truncate font-medium">{selected.label}</span>
                {selected.flag && <span className="shrink-0 text-xs text-tinta-2">{selected.value}</span>}
              </>
            ) : (
              <>
                <MapPin aria-hidden="true" className="size-4 shrink-0 text-tinta-2" />
                <span className="truncate text-tinta-2">{placeholder}</span>
              </>
            )}
          </Select.Value>
          <Select.Icon className="shrink-0 text-tinta-2">
            <ChevronDown aria-hidden="true" className="size-4" />
          </Select.Icon>
        </Select.Trigger>

        <Select.Portal>
          <Select.Positioner side="bottom" align="start" sideOffset={8} alignItemWithTrigger={false} collisionPadding={12} className="z-50">
            <Select.Popup
              style={{ maxHeight: "min(20rem, var(--available-height))" }}
              className="flex w-(--anchor-width) max-w-[calc(100vw-1.5rem)] flex-col overflow-hidden rounded-xl border border-filete bg-folha p-1.5 text-tinta shadow-[var(--sombra-flutuante)] outline-none"
            >
              <Select.List className="min-h-0 overflow-y-auto overscroll-contain scroll-py-1">
                {options.map(option => (
                  <Select.Item
                    key={option.value}
                    value={option.value}
                    label={option.label}
                    className="flex min-h-11 w-full cursor-pointer items-center gap-3 rounded-lg px-3 py-2.5 text-sm outline-none select-none data-highlighted:bg-grafite-claro data-selected:bg-azul-doc-claro"
                  >
                    {option.flag && <Image src={option.flag} alt="" aria-hidden="true" width={30} height={20} unoptimized className="h-5 w-[30px] shrink-0 rounded-sm object-cover ring-1 ring-tinta/10" />}
                    <div className="min-w-0 flex-1">
                      <Select.ItemText className="block truncate font-medium">{option.label}</Select.ItemText>
                      {option.description && <span className="mt-0.5 block truncate text-xs text-tinta-2">{option.description}</span>}
                    </div>
                    {option.flag && <span className="shrink-0 text-xs text-tinta-2">{option.value}</span>}
                    <span className="flex size-4 shrink-0 items-center justify-center text-azul-doc">
                      <Select.ItemIndicator><Check aria-hidden="true" className="size-4" /></Select.ItemIndicator>
                    </span>
                  </Select.Item>
                ))}
              </Select.List>
            </Select.Popup>
          </Select.Positioner>
        </Select.Portal>
      </Select.Root>
    </div>
  );
}
