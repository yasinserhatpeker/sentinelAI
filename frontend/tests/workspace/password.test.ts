import { afterEach, describe, expect, it, vi } from "vitest";

import { generatePassword, meetsPasswordRule, passwordStrength } from "../../src/workspace/password";
import { signupMessage } from "../../src/workspace/plan";

afterEach(() => vi.restoreAllMocks());

describe("password rule", () => {
  it("accepts eight characters with a capital letter and a special character", () => {
    for (const password of ["kavun-Z7", "Şeker#42", "İnci+908", "Çınar_55", "Ğ......."]) expect(meetsPasswordRule(password), password).toBe(true);
  });

  it("refuses a missing part, and does not count letters, digits or spaces as special", () => {
    for (const password of ["", "kavu-Z7", "kavun-z7", "kavunZ78", "kavun Z7", "kavunZğ7"]) expect(meetsPasswordRule(password), password).toBe(false);
  });

  it("states the rule in both languages without the old limit", () => {
    expect(signupMessage("signup_password_weak", "tr")).toContain("en az 8 karakter");
    expect(signupMessage("signup_password_weak", "en")).toContain("at least 8 characters");
    for (const language of ["tr", "en"] as const) expect(signupMessage("signup_password_weak", language)).not.toContain("12");
  });
});

describe("password strength", () => {
  it("rates every password outside the rule weak, however long", () => {
    expect(passwordStrength("correct horse battery staple and more")).toBe("weak");
    expect(passwordStrength("K7-x")).toBe("weak");
  });

  it("sees through common words, repeats and sequences", () => {
    for (const password of ["Password1!", "Aaaaaaa1!", "Abcd1234!", "Qwerty123!", "P@ssw0rd!", "Parola2026!", "İstanbul34!", "Şifre2026!", "Beşiktaş1903!"]) expect(passwordStrength(password), password).toBe("weak");
  });

  it("rates a password built from the name or email weak", () => {
    const person = ["Ada Lovelace", "ada.babbage@example.test"];
    for (const password of ["Lovelace1843!", "Babbage1843!", "AdaLovelace!"]) expect(passwordStrength(password, person), password).toBe("weak");
  });

  it("rises with unpredictable length", () => {
    expect(passwordStrength("kV7#mq2!")).toBe("fair");
    expect(passwordStrength("kV7#mq2!xT")).toBe("good");
    expect(passwordStrength("kV7#mq2!xT9$w")).toBe("strong");
  });
});

describe("password generator", () => {
  it("makes strong passwords with every kind of character and no look-alikes", () => {
    const passwords = Array.from({ length: 1000 }, generatePassword);
    for (const password of passwords) {
      expect(password).toMatch(/^[a-zA-Z0-9!@#$%*\-_=+?]{16}$/);
      for (const group of [/[a-z]/, /[A-Z]/, /[0-9]/, /[!@#$%*\-_=+?]/]) expect(password).toMatch(group);
      expect(password).not.toMatch(/[0Oo1lI]/);
      expect(passwordStrength(password), password).toBe("strong");
    }
    expect(new Set(passwords).size).toBe(passwords.length);
  });

  it("uses the secure random source and never Math.random", () => {
    const secure = vi.spyOn(crypto, "getRandomValues");
    const insecure = vi.spyOn(Math, "random");
    generatePassword();
    expect(secure).toHaveBeenCalled();
    expect(insecure).not.toHaveBeenCalled();
  });
});
