import { useState } from "react";
import { KeyRound, UserPlus } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { usersApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Field, Input, Select } from "@/components/ui/Form";
import { Modal } from "@/components/ui/Modal";
import { TableSkeleton } from "@/components/ui/Skeleton";
import { ErrorState } from "@/components/ui/States";
import { Td, Th, THead, TableWrap, Tr } from "@/components/ui/Table";
import { emailRule, passwordRules } from "@/lib/validation";
import { errorMessage } from "@/lib/errors";
import { formatDateTime, humanize, timeAgo } from "@/lib/format";
import type { Role, User } from "@/types/api";

const createSchema = z.object({ full_name: z.string().trim().min(1, "Enter a name").max(255), email: emailRule, role: z.string().min(1, "Choose a role"), password: passwordRules });
type CreateValues = z.infer<typeof createSchema>;
const resetSchema = z.object({ new_password: passwordRules });

function CreateUserModal({ open, onClose, onCreated, roles }: { open: boolean; onClose: () => void; onCreated: () => void; roles: { role: Role; label: string }[] }) {
  const toast = useToast();
  const { register, handleSubmit, reset, setError, formState: { errors, isSubmitting } } = useForm<CreateValues>({ resolver: zodResolver(createSchema), defaultValues: { role: "REVIEWER" } });
  const close = () => { reset(); onClose(); };
  const submit = handleSubmit(async (v) => {
    try { await usersApi.createUser({ ...v, role: v.role as Role }); toast.success("User created", v.email); close(); onCreated(); }
    catch (e) { setError("root", { message: errorMessage(e) }); }
  });
  return (
    <Modal open={open} onClose={close} title="Add user" footer={<><Button variant="secondary" onClick={close}>Cancel</Button><Button onClick={submit} loading={isSubmitting}>Create user</Button></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        <Field label="Full name" htmlFor="u-name" error={errors.full_name?.message}><Input id="u-name" invalid={!!errors.full_name} {...register("full_name")} /></Field>
        <Field label="Email" htmlFor="u-email" error={errors.email?.message}><Input id="u-email" type="email" invalid={!!errors.email} {...register("email")} /></Field>
        <Field label="Role" htmlFor="u-role" error={errors.role?.message}><Select id="u-role" {...register("role")}>{roles.map((r) => <option key={r.role} value={r.role}>{r.label}</option>)}</Select></Field>
        <Field label="Temporary password" htmlFor="u-pw" error={errors.password?.message} hint="At least 8 characters with upper- and lower-case letters and a number."><Input id="u-pw" type="password" autoComplete="new-password" invalid={!!errors.password} {...register("password")} /></Field>
        {errors.root && <p role="alert" className="text-sm text-risk-crit">{errors.root.message}</p>}
        <button type="submit" className="hidden" />
      </form>
    </Modal>
  );
}

function ResetModal({ user, onClose }: { user: User | null; onClose: () => void }) {
  const toast = useToast();
  const { register, handleSubmit, reset, setError, formState: { errors, isSubmitting } } = useForm<{ new_password: string }>({ resolver: zodResolver(resetSchema) });
  const close = () => { reset(); onClose(); };
  const submit = handleSubmit(async (v) => {
    try { await usersApi.resetPassword(user!.id, v.new_password); toast.success("Password reset", user!.email); close(); }
    catch (e) { setError("root", { message: errorMessage(e) }); }
  });
  return (
    <Modal open={!!user} onClose={close} title={`Reset password for ${user?.email ?? ""}`} footer={<><Button variant="secondary" onClick={close}>Cancel</Button><Button onClick={submit} loading={isSubmitting}>Reset password</Button></>}>
      <form onSubmit={submit} noValidate><Field label="New password" htmlFor="r-pw" error={errors.new_password?.message}><Input id="r-pw" type="password" autoComplete="new-password" invalid={!!errors.new_password} {...register("new_password")} /></Field>
        {errors.root && <p role="alert" className="mt-3 text-sm text-risk-crit">{errors.root.message}</p>}<button type="submit" className="hidden" /></form>
    </Modal>
  );
}

export default function UsersPage() {
  const { user: me } = useAuth();
  const toast = useToast();
  const users = useAsync(usersApi.listUsers, []);
  const roles = useAsync(usersApi.listRoles, []);
  const [adding, setAdding] = useState(false);
  const [resetFor, setResetFor] = useState<User | null>(null);
  const [busy, setBusy] = useState<number | null>(null);

  const patch = async (u: User, change: { role?: Role; is_active?: boolean }, msg: string) => {
    setBusy(u.id);
    try { await usersApi.updateUser(u.id, change); toast.success(msg, u.email); users.reload(); }
    catch (e) { toast.error("Couldn't update the user", errorMessage(e)); } finally { setBusy(null); }
  };

  return (
    <>
      <PageHeader title="Users & roles" subtitle="Who can sign in and what they can do. Permissions are enforced by the API, not just hidden in the UI." actions={<Button onClick={() => setAdding(true)}><UserPlus className="h-4 w-4" />Add user</Button>} />
      <div className="grid gap-4 xl:grid-cols-[1fr_20rem]">
        <Card>
          {users.error ? <ErrorState message={users.error} onRetry={users.reload} /> : !users.data ? <TableSkeleton cols={5} /> : (
            <TableWrap><THead><tr><Th>User</Th><Th>Role</Th><Th>Status</Th><Th>Last sign-in</Th><Th><span className="sr-only">Actions</span></Th></tr></THead>
              <tbody>{users.data.map((u) => { const self = u.id === me?.id; return (
                <Tr key={u.id}>
                  <Td><p className="font-medium">{u.full_name}{self && <Badge className="ml-2" tone="accent">You</Badge>}</p><p className="text-xs text-muted">{u.email}</p></Td>
                  <Td><Select aria-label={`Role for ${u.email}`} className="h-8 w-44 text-xs" value={u.role} disabled={busy === u.id || self} title={self ? "You can't change your own role" : undefined}
                    onChange={(e) => patch(u, { role: e.target.value as Role }, "Role updated")}>{roles.data?.map((r) => <option key={r.role} value={r.role}>{r.label}</option>)}</Select></Td>
                  <Td><Badge tone={u.is_active ? "teal" : "neutral"}>{u.is_active ? "Active" : "Disabled"}</Badge></Td>
                  <Td className="text-xs text-muted" title={formatDateTime(u.last_login_at)}>{timeAgo(u.last_login_at)}</Td>
                  <Td><div className="flex justify-end gap-1">
                    <Button size="sm" variant="ghost" onClick={() => setResetFor(u)} aria-label={`Reset password for ${u.email}`}><KeyRound className="h-4 w-4" /></Button>
                    <Button size="sm" variant="secondary" disabled={busy === u.id || self} onClick={() => patch(u, { is_active: !u.is_active }, u.is_active ? "User disabled" : "User enabled")}>{u.is_active ? "Disable" : "Enable"}</Button></div></Td>
                </Tr>); })}</tbody></TableWrap>)}
        </Card>
        <Card><CardHeader title="What each role can do" /><CardBody className="space-y-4">
          {roles.data?.map((r) => (<div key={r.role}><p className="text-sm font-semibold">{r.label}</p><p className="mt-1 text-xs leading-relaxed text-muted">{r.permissions.map((p) => humanize(p.replace(":", " – "))).join(" · ")}</p></div>))}
        </CardBody></Card>
      </div>
      <CreateUserModal open={adding} onClose={() => setAdding(false)} onCreated={users.reload} roles={roles.data ?? []} />
      <ResetModal user={resetFor} onClose={() => setResetFor(null)} />
    </>
  );
}
