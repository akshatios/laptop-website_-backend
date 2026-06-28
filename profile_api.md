# Profile API Guide

## Base URL
`http://127.0.0.1:8001`

## Auth Header (All routes required)
```
Authorization: Bearer <token>
```
Token login ke baad milta hai.

---

## 1. Update Name / Password
**PUT** `/api/auth/profile`

### Request Body
```json
{
  "full_name": "New Name",
  "current_password": "OldPass@123",
  "new_password": "NewPass@123"
}
```
- Sirf name change karna ho to `full_name` bhejo, password fields mat bhejo
- Sirf password change karna ho to `current_password` + `new_password` bhejo
- Dono ek saath bhi bhej sakte ho

### Response
```json
{
  "success": true,
  "message": "Profile updated successfully",
  "user": {
    "id": "user_id_here",
    "full_name": "New Name",
    "email": "user@email.com"
  }
}
```

---

## 2. Email Change — Step 1: Send OTP
**POST** `/api/auth/profile/change-email/send-otp`

### Request Body
```json
{
  "new_email": "newemail@gmail.com"
}
```

### Response
```json
{
  "success": true,
  "message": "OTP sent to new email"
}
```
OTP naye email pe aayega, 5 minute valid rahega.

---

## 3. Email Change — Step 2: Verify OTP
**POST** `/api/auth/profile/change-email/verify-otp`

### Request Body
```json
{
  "new_email": "newemail@gmail.com",
  "otp": "123456"
}
```

### Response
```json
{
  "success": true,
  "message": "Email updated successfully"
}
```

---

## Error Responses

| Status | Message |
|--------|---------|
| 401 | Token not provided |
| 401 | Invalid or expired token |
| 400 | Current password is incorrect |
| 400 | Nothing to update |
| 400 | Email already in use |
| 400 | Invalid OTP |
| 400 | OTP expired |
| 404 | User not found |

---

## Frontend Flow

### Name Change
1. Input: `full_name`
2. PUT `/api/auth/profile` with `Authorization` header

### Password Change
1. Input: `current_password` + `new_password`
2. PUT `/api/auth/profile` with `Authorization` header

### Email Change
1. Input: `new_email`
2. POST `/api/auth/profile/change-email/send-otp`
3. OTP input (6 digit)
4. POST `/api/auth/profile/change-email/verify-otp`
