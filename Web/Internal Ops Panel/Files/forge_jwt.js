const crypto = require('crypto');

function b64url(input) {
  return Buffer.from(JSON.stringify(input))
    .toString('base64')
    .replace(/=/g, '')
    .replace(/\+/g, '-')
    .replace(/\//g, '_');
}

const secret = "j6fz%Q9S2YJC?x|u";

const header = { alg: "HS256", typ: "JWT" };

const now = Math.floor(Date.now() / 1000);

const payload = {
  user: {
    username: "administrator",
    type: "local",
    roles: ["public", "admin"],
    options: {
      showSettings: true,
      showDesigner: true,
      showLogs: true,
      allowBackupOps: true,
      allowScheduledJobs: true,
      allowStoredJobs: true,
      extendedTokenExpiration: true
    }
  },
  access: true,
  iat: now,
  exp: now + 60 * 60 * 24, // 24h
  iss: "ansibleforms"
};

const headerEnc = b64url(header);
const payloadEnc = b64url(payload);
const signingInput = `${headerEnc}.${payloadEnc}`;

const signature = crypto.createHmac('sha256', secret)
  .update(signingInput)
  .digest('base64')
  .replace(/=/g, '')
  .replace(/\+/g, '-')
  .replace(/\//g, '_');

const token = `${signingInput}.${signature}`;
console.log(token);
