import { addTypeofGoalToGoalTypeAPI, createGoalAPI, createNewTypeofGoalAPI, deleteAllTypeofGoalAPI, deleteGoalAPI, deleteTypeofGoalOnGoalTypeAPI, getAllGoalAPI, getAllGoalByUserIdAPI, getAllTypeofGoalAPI, getGoalByIdAPI, getTypeofGoalByIdAPI, updateGoalAPI, updateTypeofGoalAPI, uploadFileBackgroundAPI } from 'controllers/client/apiController/apiGoalController';
import { loginAPI, logoutAPI, getAccountAPI, registerAPI, changePasswordAPI } from 'controllers/client/apiController/apiLoginController';
import { deleteUserAPI, getAllUserAPI, getUserByIdAPI, updateUserAPI } from 'controllers/client/apiController/apiUserController';
import express, { Express, Router } from 'express';
import { checkValidJWT } from 'src/middleware/jwt.middleware';
import { authorizeRole } from "src/middleware/authRole.middleware";
import { createTaskAPI, deleteTaskAPI, getTaskByIdOfGoal, updateStatusTask, updateTaskAPI, updateTaskColumn, updateTaskOrders } from 'controllers/client/apiController/apiTaskController';
import { createColumnForGoalId, deleteColumnAPI, getAllColumnAPI, updateColumnAPI } from 'controllers/client/apiController/apiColumnController';
import fileUploadMiddleware from 'src/middleware/multer';
import { createEmployeeAPI, getAllEmployeeAPI, getFilteredEmployeeAPI } from 'controllers/client/apiController/apiEmployeeController';
import { create } from 'domain';
import { getAllDepartmentAPI } from 'controllers/client/apiController/apiDepartmentController';

const router = express.Router();

const apiRoutes = (app: Express) => {

    // Authentication
    // Login/Logout
    router.post('/login', loginAPI);
    router.post('/logout', logoutAPI);
    // Register (Create A New User)
    // router.post('/user/register', registerAPI);
    router.post('/user/register', registerAPI);
    // Get Account
    router.get('/account', getAccountAPI);

    // Employee
    router.get('/employee', getAllEmployeeAPI);
    router.post('/employee', fileUploadMiddleware('avatar_url'), createEmployeeAPI);
    router.get('/employee/filter', getFilteredEmployeeAPI);

    // Department
    router.get('/department', getAllDepartmentAPI);

    // Change Password
    router.post('/change-password', changePasswordAPI);


    // User
    router.get('/user', getAllUserAPI);
    router.get('/user/:id', getUserByIdAPI);
    router.put('/user/:id', updateUserAPI);
    router.delete('/user/:id', authorizeRole(["ADMIN"]), deleteUserAPI);

    // Goal
    router.post('/goal', createGoalAPI);
    router.post('/goal/upload',
        fileUploadMiddleware('background'),
        createGoalAPI
    );

    // router.get('/goal', getAllGoalAPI);
    router.get('/goal', getAllGoalByUserIdAPI);
    router.get('/goal/:id', getGoalByIdAPI);
    router.put('/goal/:id', fileUploadMiddleware('background'), updateGoalAPI);
    router.delete('/goal/:id', deleteGoalAPI);

    // Type of Goal
    router.get('/type-of-goal', getAllTypeofGoalAPI);
    router.get('/type-of-goal/:idGoal', getTypeofGoalByIdAPI);
    router.post('/type-of-goal/:idGoal', createNewTypeofGoalAPI);
    router.put('/type-of-goal/:idTypeGoal', updateTypeofGoalAPI);
    router.delete('/type-of-goal', deleteTypeofGoalOnGoalTypeAPI);
    router.delete('/type-of-goal/:idTypeGoal', deleteAllTypeofGoalAPI);
    router.post('/goal/update/type-of-goal', addTypeofGoalToGoalTypeAPI);

    // Task
    // router.get('/task/:idGoal', getTaskByIdOfGoal);
    router.get('/goal/:idGoal/task', getTaskByIdOfGoal);
    router.put('/goal/:idGoal/task/:idTask/status', updateStatusTask);
    router.put('/goal/:idGoal/task/:idTask/move', updateTaskColumn);
    router.put('/goal/:idGoal/task/reorder', updateTaskOrders);
    router.post('/goal/:idGoal/task', createTaskAPI);
    router.put('/goal/:idGoal/task/:idTask', updateTaskAPI);
    router.delete('/goal/:idGoal/task/:idTask', deleteTaskAPI);

    // Column
    router.get('/goal/:idGoal/column', getAllColumnAPI);
    router.post('/goal/:idGoal/column', createColumnForGoalId);
    router.delete('/goal/:idGoal/column/:idColumn', deleteColumnAPI);
    router.put('/goal/:idGoal/column/:idColumn', updateColumnAPI);

    app.use('/api', checkValidJWT, router);
}

export default apiRoutes;