import { describe, it, expect, beforeEach, vi } from "vitest";

// 1. Mock LocalStorage in memory
const mockStore: Record<string, string> = {};

const localStorageMock = {
  getItem: vi.fn((key: string) => mockStore[key] || null),
  setItem: vi.fn((key: string, value: string) => {
    mockStore[key] = value;
  }),
  removeItem: vi.fn((key: string) => {
    delete mockStore[key];
  }),
  clear: vi.fn(() => {
    for (const key in mockStore) {
      delete mockStore[key];
    }
  }),
};

Object.defineProperty(globalThis, "localStorage", {
  value: localStorageMock,
  writable: true,
});

// 2. Mock Cryptographic functions (crypto.randomUUID and crypto.subtle.digest)
const cryptoMock = {
  randomUUID: vi.fn(() => "11111111-2222-3333-4444-555555555555"),
  subtle: {
    digest: vi.fn(async () => {
      // Returns a dummy 32-byte array (resulting in 64 hex characters)
      return new Uint8Array(32).fill(9).buffer;
    }),
  },
};

Object.defineProperty(globalThis, "crypto", {
  value: cryptoMock,
  writable: true,
});

// 3. Mock IndexedDB to trigger fallback logic immediately
Object.defineProperty(globalThis, "indexedDB", {
  value: {
    open: vi.fn(() => {
      throw new Error("IndexedDB is disabled for unit tests");
    }),
  },
  writable: true,
});

// Now import the device utility functions to test
import {
  getOrCreateDeviceUuid,
  computeFingerprintHash,
  getDeviceIdentity,
} from "../../../frontend/app/lib/device";

describe("device identity utilities", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  describe("getOrCreateDeviceUuid", () => {
    it("should generate a new UUID on first call and store it in localStorage", async () => {
      const uuid = await getOrCreateDeviceUuid();

      // Verify mock UUID returned
      expect(uuid).toBe("11111111-2222-3333-4444-555555555555");

      // Verify it called setItem with the key and UUID value
      expect(localStorage.setItem).toHaveBeenCalledWith("device_uuid", uuid);
    });

    it("should retrieve the existing UUID from localStorage if already set", async () => {
      localStorage.setItem(
        "device_uuid",
        "99999999-9999-9999-9999-999999999999",
      );

      const uuid = await getOrCreateDeviceUuid();
      expect(uuid).toBe("99999999-9999-9999-9999-999999999999");
    });
  });

  describe("computeFingerprintHash", () => {
    it("should return a 64-character SHA-256 hex string hash of client attributes", async () => {
      const hash = await computeFingerprintHash();

      // Verify length matches SHA-256 (64 hex characters)
      expect(hash).toBeDefined();
      expect(hash.length).toBe(64);
      expect(hash).toMatch(/^[a-f0-9]{64}$/);
    });

    it("should compute consistent hashes for identical browser settings", async () => {
      const hash1 = await computeFingerprintHash();
      const hash2 = await computeFingerprintHash();

      expect(hash1).toBe(hash2);
    });
  });

  describe("getDeviceIdentity", () => {
    it("should return both the device UUID and fingerprint hash in an identity object", async () => {
      const identity = await getDeviceIdentity();

      expect(identity).toHaveProperty("deviceUuid");
      expect(identity).toHaveProperty("fingerprintHash");
      expect(identity.deviceUuid).toBe("11111111-2222-3333-4444-555555555555");
      expect(identity.fingerprintHash.length).toBe(64);
    });
  });
});
