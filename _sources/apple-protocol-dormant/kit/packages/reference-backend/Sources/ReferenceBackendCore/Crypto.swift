import Foundation

public enum SHA256 {
    private static let constants: [UInt32] = [
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2,
    ]

    public static func digest(_ input: [UInt8]) -> [UInt8] {
        var message = input
        let bitLength = UInt64(message.count) * 8
        message.append(0x80)
        while message.count % 64 != 56 { message.append(0) }
        message.append(contentsOf: withUnsafeBytes(of: bitLength.bigEndian, Array.init))
        var hash: [UInt32] = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
        for offset in stride(from: 0, to: message.count, by: 64) {
            var words = [UInt32](repeating: 0, count: 64)
            for index in 0..<16 {
                let start = offset + index * 4
                words[index] = UInt32(message[start]) << 24 | UInt32(message[start + 1]) << 16 | UInt32(message[start + 2]) << 8 | UInt32(message[start + 3])
            }
            for index in 16..<64 {
                let x = words[index - 15]
                let y = words[index - 2]
                let s0 = rotate(x, 7) ^ rotate(x, 18) ^ (x >> 3)
                let s1 = rotate(y, 17) ^ rotate(y, 19) ^ (y >> 10)
                words[index] = words[index - 16] &+ s0 &+ words[index - 7] &+ s1
            }
            var a = hash[0], b = hash[1], c = hash[2], d = hash[3]
            var e = hash[4], f = hash[5], g = hash[6], h = hash[7]
            for index in 0..<64 {
                let sigma1 = rotate(e, 6) ^ rotate(e, 11) ^ rotate(e, 25)
                let choice = (e & f) ^ ((~e) & g)
                let temp1 = h &+ sigma1 &+ choice &+ constants[index] &+ words[index]
                let sigma0 = rotate(a, 2) ^ rotate(a, 13) ^ rotate(a, 22)
                let majority = (a & b) ^ (a & c) ^ (b & c)
                let temp2 = sigma0 &+ majority
                h = g; g = f; f = e; e = d &+ temp1
                d = c; c = b; b = a; a = temp1 &+ temp2
            }
            hash[0] &+= a; hash[1] &+= b; hash[2] &+= c; hash[3] &+= d
            hash[4] &+= e; hash[5] &+= f; hash[6] &+= g; hash[7] &+= h
        }
        return hash.flatMap { value in withUnsafeBytes(of: value.bigEndian, Array.init) }
    }

    public static func hex(_ data: Data) -> String { digest(Array(data)).map { String(format: "%02x", $0) }.joined() }
    private static func rotate(_ value: UInt32, _ count: UInt32) -> UInt32 { (value >> count) | (value << (32 - count)) }
}

public struct PasswordHash: Codable, Equatable, Sendable {
    public let salt: String
    public let digest: String
    public let iterations: Int
}

public struct PBKDF2PasswordHasher: Sendable {
    public let iterations: Int
    public init(iterations: Int = 120_000) { precondition(iterations >= 1_000); self.iterations = iterations }

    public func hash(_ password: String, salt: Data? = nil) -> PasswordHash {
        let salt = salt ?? Data(UUID().uuidString.utf8)
        let derived = derive(password: Data(password.utf8), salt: salt, iterations: iterations, length: 32)
        return PasswordHash(salt: salt.base64EncodedString(), digest: derived.base64EncodedString(), iterations: iterations)
    }

    public func verify(_ password: String, against stored: PasswordHash) -> Bool {
        guard let salt = Data(base64Encoded: stored.salt), let expected = Data(base64Encoded: stored.digest) else { return false }
        let actual = derive(password: Data(password.utf8), salt: salt, iterations: stored.iterations, length: expected.count)
        return constantTimeEqual(actual, expected)
    }

    private func derive(password: Data, salt: Data, iterations: Int, length: Int) -> Data {
        var result = Data()
        var blockIndex: UInt32 = 1
        while result.count < length {
            var initial = salt
            initial.append(contentsOf: withUnsafeBytes(of: blockIndex.bigEndian, Array.init))
            var unit = hmac(key: password, message: initial)
            var block = unit
            if iterations > 1 {
                for _ in 2...iterations {
                    unit = hmac(key: password, message: unit)
                    for index in block.indices { block[index] ^= unit[index] }
                }
            }
            result.append(block)
            blockIndex &+= 1
        }
        return result.prefix(length)
    }

    private func hmac(key: Data, message: Data) -> Data {
        let blockSize = 64
        var keyBytes = Array(key)
        if keyBytes.count > blockSize { keyBytes = SHA256.digest(keyBytes) }
        keyBytes += [UInt8](repeating: 0, count: blockSize - keyBytes.count)
        let outer = keyBytes.map { $0 ^ 0x5c }
        let inner = keyBytes.map { $0 ^ 0x36 }
        let innerDigest = SHA256.digest(inner + Array(message))
        return Data(SHA256.digest(outer + innerDigest))
    }

    private func constantTimeEqual(_ lhs: Data, _ rhs: Data) -> Bool {
        guard lhs.count == rhs.count else { return false }
        return zip(lhs, rhs).reduce(UInt8(0)) { $0 | ($1.0 ^ $1.1) } == 0
    }
}
