import { z } from "zod";

const emailField = z
  .string()
  .trim()
  .min(1, "Please enter a valid email address.")
  .max(254, "Email address must be 254 characters or fewer.")
  .pipe(z.email("Please enter a valid email address."));

const passwordField = (label = "password") =>
  z
    .string()
    .min(8, `Use at least 8 characters for ${label}.`)
    .max(128, `Password must be 128 characters or fewer.`);

export const loginSchema = z.object({
  email: emailField,
  password: z
    .string()
    .min(1, "Please enter your password.")
    .max(128, "Password must be 128 characters or fewer."),
});

export const signupSchema = z
  .object({
    name: z
      .string()
      .trim()
      .min(1, "Please enter your name.")
      .max(80, "Name must be 80 characters or fewer."),
    email: emailField,
    password: passwordField("your password"),
    confirmPassword: z.string(),
    accepted: z.literal(true, {
      error: "Please accept the Terms of Service and Privacy Policy.",
    }),
  })
  .refine((v) => v.password === v.confirmPassword, {
    message: "Passwords do not match.",
    path: ["confirmPassword"],
  });

export const authDialogSignupSchema = z.object({
  name: z
    .string()
    .trim()
    .max(80, "Name must be 80 characters or fewer."),
  email: emailField,
  password: passwordField("your password"),
});

export const forgotPasswordSchema = z.object({
  email: emailField,
});

export const resetPasswordSchema = z
  .object({
    token: z
      .string()
      .trim()
      .min(20, "This reset link is invalid. Request a new one.")
      .max(200, "This reset link is invalid. Request a new one."),
    password: passwordField("the new password"),
    confirmPassword: z.string(),
  })
  .refine((v) => v.password === v.confirmPassword, {
    message: "The two passwords are different.",
    path: ["confirmPassword"],
  });

export const profileUpdateSchema = z
  .object({
    name: z.string().trim().max(80, "Name must be 80 characters or fewer."),
    email: emailField,
    currentEmail: z.string(),
    currentPassword: z.string().max(128, "Password must be 128 characters or fewer."),
  })
  .superRefine((v, ctx) => {
    const emailChanged = v.email.toLowerCase() !== v.currentEmail.trim().toLowerCase();
    if (emailChanged && !v.currentPassword) {
      ctx.addIssue({
        code: "custom",
        message: "Enter your current password to change your email.",
        path: ["currentPassword"],
      });
    }
  });

export const changePasswordSchema = z
  .object({
    currentPassword: z
      .string()
      .min(1, "Enter your current password.")
      .max(128, "Password must be 128 characters or fewer."),
    newPassword: passwordField("the new password"),
    confirmPassword: z.string(),
  })
  .refine((v) => v.newPassword === v.confirmPassword, {
    message: "The two new passwords are different.",
    path: ["confirmPassword"],
  });

export const deleteAccountSchema = z.object({
  password: z
    .string()
    .min(1, "Enter your password to confirm.")
    .max(128, "Password must be 128 characters or fewer."),
});

export const createJobSchema = z.object({
  upload_id: z.string().min(1, "Wait for your photo to finish uploading.").max(64),
  extra_upload_ids: z.array(z.string().min(1).max(64)).max(2).optional(),
  jewellery_type: z.string().min(1, "Choose a jewellery type."),
  style: z.string().min(1, "Choose a look."),
  output_format: z.string().min(1, "Choose an output format."),
  quality: z.enum(["standard", "premium"], {
    error: "Choose Standard or Premium quality.",
  }),
  exact_piece: z.boolean().optional(),
  notes: z
    .string()
    .trim()
    .max(300, "Jewellery details and notes must be 300 characters or fewer.")
    .nullable(),
});

export const reportSchema = z.object({
  message: z
    .string()
    .trim()
    .min(5, "Tell us a little more (at least 5 characters).")
    .max(1000, "Report message must be 1000 characters or fewer."),
});

/** Extract the first user-facing validation message from a failed safeParse result. */
export function firstZodError(error: z.ZodError): string {
  return error.issues[0]?.message || "Please check your inputs and try again.";
}
