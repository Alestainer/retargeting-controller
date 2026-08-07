/// <reference types="vite/client" />

declare module "*.xml?raw" { const value: string; export default value; }

declare module "*.xml?raw" {
  const content: string;
  export default content;
}
