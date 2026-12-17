/** Sign-up password: the rule the server enforces, a strength estimate and a generator. */

export type PasswordStrength = "weak" | "fair" | "good" | "strong";
export const STRENGTH_LEVELS: readonly PasswordStrength[] = ["weak", "fair", "good", "strong"];

const MIN_LENGTH = 8;
const SPECIAL = /[^\p{L}\p{N}\s]/u;

/** Mirrors the server rule. The server also refuses common passwords and ones close to the person. */
export function meetsPasswordRule(password: string): boolean {
  return [...password].length >= MIN_LENGTH && /\p{Lu}/u.test(password) && SPECIAL.test(password);
}

// Written without accents; passwords are compared the same way, so Turkish spellings match too.
const COMMON_WORDS = [
  "password", "passw0rd", "p@ssword", "p@ssw0rd", "parola", "sifre", "welcome", "letmein", "admin",
  "login", "secret", "master", "dragon", "monkey", "football", "baseball", "sunshine", "princess",
  "iloveyou", "superman", "batman", "shadow", "trustno1", "hosgeldin", "merhaba", "istanbul", "ankara",
  "galatasaray", "fenerbahce", "besiktas", "trabzonspor", "turkiye", "sentinel",
];
const SEQUENCES = ["abcdefghijklmnopqrstuvwxyz", "01234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm"]
  .flatMap((row) => [row, [...row].reverse().join("")]);

/** Lower case without accents; the dotless i becomes a plain one. */
const plain = (text: string) => text.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/\u0131/g, "i");

/** How many characters from `start` follow the alphabet, the digits or a keyboard row. */
function sequenceLength(text: string, start: number): number {
  let length = 1;
  while (start + length < text.length && SEQUENCES.some((row) => row.includes(text.slice(start, start + length + 1)))) length += 1;
  return length;
}

/** Length with every predictable part (known word, year, repeated character, sequence) counted once. */
function unpredictableLength(password: string, personal: readonly string[]): number {
  const text = plain(password);
  const words = [...COMMON_WORDS, ...personal.flatMap((value) => plain(value).split(/[^\p{L}\p{N}]+/u)).filter((part) => part.length >= 3)];
  let count = 0;
  for (let index = 0; index < text.length; count += 1) {
    const word = Math.max(0, ...words.filter((candidate) => text.startsWith(candidate, index)).map((candidate) => candidate.length));
    let repeat = 1;
    while (text[index + repeat] === text[index]) repeat += 1;
    const sequence = sequenceLength(text, index);
    const year = /^(19|20)\d\d/.test(text.slice(index, index + 4)) ? 4 : 1;
    index += Math.max(word, year, repeat >= 3 ? repeat : 1, sequence >= 3 ? sequence : 1);
  }
  return count;
}

const GROUPS: readonly [RegExp, number][] = [
  [/[a-z]/, 26], [/[A-Z]/, 26], [/[0-9]/, 10], [SPECIAL, 33], [/[^\x00-\x7f]/, 40],
];

/** An estimate, not a guarantee. `personal` holds the name and email typed in the same form. */
export function passwordStrength(password: string, personal: readonly string[] = []): PasswordStrength {
  if (!meetsPasswordRule(password)) return "weak";
  const pool = GROUPS.reduce((size, [pattern, characters]) => size + (pattern.test(password) ? characters : 0), 0);
  const bits = unpredictableLength(password, personal) * Math.log2(pool);
  if (bits < 40) return "weak";
  if (bits < 60) return "fair";
  return bits < 80 ? "good" : "strong";
}

// Without 0 O o 1 l I, which are easy to misread.
const GENERATOR_GROUPS = ["abcdefghijkmnpqrstuvwxyz", "ABCDEFGHJKLMNPQRSTUVWXYZ", "23456789", "!@#$%*-_=+?"];
const GENERATED_LENGTH = 16;

/** Secure random integer below `limit`. Values that would favour low numbers are drawn again. */
function randomBelow(limit: number): number {
  const ceiling = 256 - (256 % limit);
  const byte = new Uint8Array(1);
  do crypto.getRandomValues(byte); while (byte[0]! >= ceiling);
  return byte[0]! % limit;
}

function drawPassword(): string {
  const pick = (characters: string) => characters[randomBelow(characters.length)]!;
  const all = GENERATOR_GROUPS.join("");
  const characters = GENERATOR_GROUPS.map(pick);
  while (characters.length < GENERATED_LENGTH) characters.push(pick(all));
  for (let index = characters.length - 1; index > 0; index -= 1) {
    const other = randomBelow(index + 1);
    [characters[index], characters[other]] = [characters[other]!, characters[index]!];
  }
  return characters.join("");
}

/** Drawn again in the rare case that chance puts sequences such as "abc" in it. */
export function generatePassword(): string {
  let password = drawPassword();
  while (passwordStrength(password) !== "strong") password = drawPassword();
  return password;
}
