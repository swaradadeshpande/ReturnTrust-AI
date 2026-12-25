import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { authApi } from "@/api";
import { Modal } from "@/components/ui/Modal";
import { Button } from "@/components/ui/Button";
import { Field, Input } from "@/components/ui/Form";
import { useToast } from "@/context/ToastContext";
import { errorMessage } from "@/lib/errors";
import { passwordRules } from "@/lib/validation";

const schema = z.object({
  current_password: z.string().min(1, "Enter your current password"),
  new_password: passwordRules,
  confirm: z.string(),
}).refine((v) => v.new_password === v.confirm, { path: ["confirm"], message: "Passwords don't match" });
type Values = z.infer<typeof schema>;

export function ChangePasswordModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const toast = useToast();
  const { register, handleSubmit, reset, setError, formState: { errors, isSubmitting } } = useForm<Values>({ resolver: zodResolver(schema) });
  const close = () => { reset(); onClose(); };
  const submit = handleSubmit(async (v) => {
    try {
      await authApi.changePassword(v.current_password, v.new_password);
      toast.success("Password updated");
      close();
    } catch (e) { setError("root", { message: errorMessage(e) }); }
  });
  return (
    <Modal open={open} onClose={close} title="Change password"
      footer={<><Button variant="secondary" onClick={close}>Cancel</Button><Button onClick={submit} loading={isSubmitting}>Update password</Button></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        <Field label="Current password" htmlFor="cp-cur" error={errors.current_password?.message}><Input id="cp-cur" type="password" autoComplete="current-password" invalid={!!errors.current_password} {...register("current_password")} /></Field>
        <Field label="New password" htmlFor="cp-new" error={errors.new_password?.message} hint="At least 8 characters with upper- and lower-case letters and a number."><Input id="cp-new" type="password" autoComplete="new-password" invalid={!!errors.new_password} {...register("new_password")} /></Field>
        <Field label="Confirm new password" htmlFor="cp-conf" error={errors.confirm?.message}><Input id="cp-conf" type="password" autoComplete="new-password" invalid={!!errors.confirm} {...register("confirm")} /></Field>
        {errors.root && <p role="alert" className="text-sm text-risk-crit">{errors.root.message}</p>}
        <button type="submit" className="hidden" />
      </form>
    </Modal>
  );
}
