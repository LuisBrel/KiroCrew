declare const process: {
  argv: string[];
  stdin: { setEncoding(encoding: string): void; on(event: "data", callback: (chunk: string) => void): void; on(event: "end", callback: () => void): void };
  stdout: { write(data: string): void };
  stderr: { write(data: string): void };
  exitCode?: number;
};

declare module "node:fs" {
  export const constants: { O_RDONLY: number; O_WRONLY: number; O_CREAT: number; O_EXCL: number; O_NOFOLLOW: number };
  export function openSync(path: string, flags: number, mode?: number): number;
  export function closeSync(fd: number): void;
  export function fsyncSync(fd: number): void;
  export function fstatSync(fd: number): { isFile(): boolean; size: number };
  export function readSync(fd: number, bytes: Uint8Array, offset: number, length: number, position: number | null): number;
  export function renameSync(from: string, to: string): void;
  export function unlinkSync(path: string): void;
  export function opendirSync(path: string): { readSync(): { name: string; isDirectory(): boolean; isSymbolicLink(): boolean } | null; closeSync(): void };

  export function readFileSync(path: string, encoding: "utf8"): string;
  export function writeFileSync(path: string | number, data: string, options?: { encoding?: string; flag?: string; mode?: number }): void;
  export function appendFileSync(path: string, data: string, options?: { encoding?: string; mode?: number }): void;
  export function readdirSync(path: string, options: { withFileTypes: true }): Array<{ name: string; isDirectory(): boolean; isFile(): boolean; isSymbolicLink(): boolean }>;
  export function lstatSync(path: string): { isSymbolicLink(): boolean; size: number };
  export function realpathSync(path: string): string;
  export function existsSync(path: string): boolean;
  export function mkdirSync(path: string, options: { recursive: true; mode?: number }): void;
}
declare module "node:path" {
  export function resolve(...paths: string[]): string;
  export function relative(from: string, to: string): string;
  export function dirname(path: string): string;
  export function join(...paths: string[]): string;
  export const sep: string;
}
declare module "node:crypto" {
  export function createHash(algorithm: string): { update(data: string): { digest(encoding: "hex"): string } };
  export function randomBytes(size: number): { toString(encoding: "hex"): string };
  export function timingSafeEqual(left: Uint8Array, right: Uint8Array): boolean;
}
