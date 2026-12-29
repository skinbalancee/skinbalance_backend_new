import type { User } from './entities/user.entity.js';

export interface UserView {
  id: string;
  name: string;
  email: string;
  age: number | null;
  gender: string | null;
  createdAt: Date;
}

export function toUserView(user: User): UserView {
  return {
    id: user.id,
    name: user.name,
    email: user.email,
    age: user.age,
    gender: user.gender,
    createdAt: user.createdAt,
  };
}
